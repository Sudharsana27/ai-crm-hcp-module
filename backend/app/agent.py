from __future__ import annotations

import json
import re
from datetime import date, timedelta
from typing import Any, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from .database import settings
from .models import HCP, Interaction, SampleRequest
from .schemas import InteractionCreate, InteractionUpdate


class AgentState(TypedDict, total=False):
    hcp_id: int
    message: str
    history: list[dict[str, str]]
    intent: str
    extracted: dict[str, Any]
    tool_results: list[dict[str, Any]]
    reply: str
    interaction_id: int | None
    form_update: dict[str, Any]
    current_form: dict[str, Any]


def _safe_json(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        lines = [line for line in text.splitlines() if not line.strip().startswith("```")]
        text = "\n".join(lines).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {}


class HCPAgent:
    def __init__(self, db: Session):
        self.db = db
        self.llm = self._build_llm()
        self.graph = self._build_graph()

    def invoke(
        self,
        hcp_id: int,
        message: str,
        history: list[dict[str, str]] | None = None,
        current_form: dict[str, Any] | None = None,
    ) -> AgentState:
        state: AgentState = {
            "hcp_id": hcp_id,
            "message": message,
            "history": history or [],
            "tool_results": [],
            "interaction_id": None,
            "form_update": {},
            "current_form": current_form or {},
        }
        return self.graph.invoke(state)

    def demo_all_tools(self, hcp_id: int) -> list[dict[str, Any]]:
        log_result = self.log_interaction(
            hcp_id=hcp_id,
            channel="In-person",
            objective="Discuss new cardiometabolic clinical evidence",
            products_discussed="AvoStat, GlucoTrack",
            notes="Dr. Mehta was positive about outcome data, asked for renal subgroup evidence, and requested a follow-up next week.",
        )
        interaction_id = log_result["interaction"]["id"]
        return [
            log_result,
            self.edit_interaction(interaction_id, {"next_action": "Send renal subgroup paper and schedule follow-up"}),
            self.get_hcp_profile(hcp_id),
            self.plan_follow_up(hcp_id, "renal subgroup evidence"),
            self.request_samples(hcp_id, "AvoStat", 4),
            self.compliance_check("Promised only approved literature and no off-label claims."),
        ]

    def _build_llm(self):
        if not settings.groq_api_key:
            return None
        try:
            from langchain_groq import ChatGroq

            return ChatGroq(
                api_key=settings.groq_api_key,
                model=settings.groq_model,
                temperature=0.1,
            )
        except Exception:
            return None

    def _build_graph(self):
        graph = StateGraph(AgentState)
        graph.add_node("understand", self._understand)
        graph.add_node("act", self._act)
        graph.add_node("respond", self._respond)
        graph.set_entry_point("understand")
        graph.add_edge("understand", "act")
        graph.add_edge("act", "respond")
        graph.add_edge("respond", END)
        return graph.compile()

    def _understand(self, state: AgentState) -> AgentState:
        extracted: dict[str, Any] = {"intent": "log_interaction"}
        lowered_message = state["message"].lower()
        if "summarize" in lowered_message or "summary" in lowered_message:
            state["intent"] = "summarize_interaction"
            state["extracted"] = {"intent": "summarize_interaction"}
            return state
        if "follow-up" in lowered_message or "follow up" in lowered_message or "followup" in lowered_message:
            if any(word in lowered_message for word in ["suggest", "recommend", "recommendation", "action", "actions"]):
                state["intent"] = "suggest_follow_up"
                state["extracted"] = {"intent": "suggest_follow_up"}
                return state
        if self.llm:
            prompt = [
                SystemMessage(
                    content=(
                        "You are an AI-first life sciences CRM assistant. "
                        f"Today is {date.today().isoformat()}. "
                        "You MUST extract only facts explicitly stated in the user's message. "
                        "Do not use database records, demo HCPs, examples, prior assumptions, or invented names. "
                        "If a field is not explicitly present, return null for that field. "
                        "If the user says today/tomorrow/next Friday, preserve that phrase in follow_up when it is a follow-up, "
                        "and use today's ISO date only for interaction_date when the interaction itself happened today. "
                        "Return strict JSON only with this exact shape: "
                        "{"
                        "\"intent\":\"log_interaction|edit_interaction|summarize_interaction|suggest_follow_up|plan_follow_up|request_samples|compliance_check|get_hcp_profile\","
                        "\"hcp_name\":null,"
                        "\"hospital\":null,"
                        "\"interaction_type\":null,"
                        "\"interaction_date\":null,"
                        "\"interaction_time\":null,"
                        "\"attendees\":null,"
                        "\"topics_discussed\":null,"
                        "\"sentiment\":null,"
                        "\"materials_shared\":null,"
                        "\"samples_distributed\":null,"
                        "\"outcomes\":null,"
                        "\"follow_up\":null,"
                        "\"product\":null,"
                        "\"quantity\":null,"
                        "\"interaction_id\":null"
                        "}. "
                        "Use intent log_interaction for initial capture, edit_interaction when the user corrects "
                        "specific fields, summarize_interaction when the user asks to summarize, generate a CRM summary, "
                        "or summarize the current interaction, suggest_follow_up when the user asks for recommended follow-up "
                        "actions or suggestions based on the current interaction, plan_follow_up for scheduling a concrete next step, request_samples for samples, "
                        "compliance_check for claims/material review, and get_hcp_profile for profile questions. "
                        "For edit_interaction, return only the corrected fields and null for untouched fields. "
                        "For summarize_interaction, do not extract new form fields from the message."
                    )
                ),
                HumanMessage(content=state["message"]),
            ]
            try:
                result = self.llm.invoke(prompt)
                extracted = _safe_json(result.content)
            except Exception:
                extracted = self._fallback_extract(state["message"])
                extracted["llm_warning"] = "Groq LLM call failed, so local extraction fallback was used for the demo."
        else:
            extracted = self._fallback_extract(state["message"])
            extracted["llm_warning"] = "Groq API key is not configured, so local extraction fallback was used for the demo."

        state["intent"] = extracted.get("intent", "log_interaction")
        state["extracted"] = extracted
        return state

    def _fallback_extract(self, message: str) -> dict[str, Any]:
        text = message.strip()
        lowered = text.lower()

        intent = "log_interaction"
        if "summarize" in lowered or "summary" in lowered:
            intent = "summarize_interaction"
        elif "correction" in lowered or "actually" in lowered or "correct" in lowered or "update" in lowered:
            intent = "edit_interaction"
        elif ("follow-up" in lowered or "follow up" in lowered or "followup" in lowered) and any(
            word in lowered for word in ["suggest", "recommend", "action", "actions"]
        ):
            intent = "suggest_follow_up"
        elif "sample" in lowered:
            intent = "request_samples"
        elif "compliance" in lowered or "off-label" in lowered or "guaranteed" in lowered or "no side effects" in lowered:
            intent = "compliance_check"

        doctor_match = re.search(r"\bDr\.?\s+([A-Za-z]+(?:\s+(?!at\b|in\b|with\b|from\b)[A-Za-z]+)?)", text, flags=re.IGNORECASE)
        hcp_name = None
        if doctor_match:
            raw_name = doctor_match.group(1).strip()
            hcp_name = "Dr. " + " ".join(part.capitalize() for part in raw_name.split())

        hospital_match = re.search(r"\b(?:at|in)\s+([A-Z][A-Za-z]*(?:\s+[A-Z][A-Za-z]*)*\s+(?:Hospital|Clinic|Medical Center|Institute))", text)
        hospital = hospital_match.group(1).strip() if hospital_match else None

        topics = None
        topic_match = re.search(r"\bdiscussed(?:\s+about)?\s+(.+?)(?:\.|,|;|$)", text, flags=re.IGNORECASE)
        if topic_match:
            topics = topic_match.group(1).strip()

        sentiment = None
        if "positive" in lowered:
            sentiment = "positive"
        elif "negative" in lowered:
            sentiment = "negative"
        elif "neutral" in lowered:
            sentiment = "neutral"

        materials = []
        if "brochure" in lowered:
            materials.append("brochures")
        if "presentation" in lowered:
            materials.append("presentation")
        if "sample" in lowered:
            materials.append("samples")

        follow_up = None
        follow_match = re.search(r"(?:follow up|follow-up|next follow up)\s+(?:is\s+|on\s+|next\s+)?([A-Za-z]+|\d{1,2}[/-]\d{1,2}[/-]\d{2,4})", text, flags=re.IGNORECASE)
        if follow_match:
            value = follow_match.group(1).strip()
            follow_up = f"next {value.capitalize()}" if "next" in follow_match.group(0).lower() and not value.lower().startswith("next") else value

        interaction_date = str(date.today()) if "today" in lowered else None

        return {
            "intent": intent,
            "hcp_name": hcp_name,
            "hospital": hospital,
            "interaction_type": "Meeting" if intent == "log_interaction" else None,
            "interaction_date": interaction_date,
            "interaction_time": None,
            "attendees": None,
            "topics_discussed": topics,
            "sentiment": sentiment,
            "materials_shared": ", ".join(materials) if materials else None,
            "samples_distributed": None,
            "outcomes": None,
            "follow_up": follow_up,
            "product": topics,
            "quantity": None,
            "interaction_id": None,
        }

    def _act(self, state: AgentState) -> AgentState:
        extracted = state.get("extracted", {})
        intent = state.get("intent", "log_interaction")
        results = state.get("tool_results", [])
        state["form_update"] = self._form_update(extracted, include_defaults=intent == "log_interaction")

        if intent == "edit_interaction":
            results.append(self.edit_interaction_tool(extracted))
        elif intent == "summarize_interaction":
            state["form_update"] = {}
            results.append(self.summarize_interaction_tool(state.get("current_form", {})))
        elif intent == "suggest_follow_up":
            state["form_update"] = {}
            results.append(self.suggest_follow_up_tool(state.get("current_form", {})))
        elif intent == "get_hcp_profile":
            results.append(self.get_hcp_profile(state["hcp_id"]))
        elif intent == "llm_error":
            results.append({"tool": "LLM Extraction", "message": extracted.get("error", "LLM extraction failed."), "form_update": {}})
        elif intent == "plan_follow_up":
            result = self.plan_follow_up(state["hcp_id"], extracted.get("follow_up") or extracted.get("topics_discussed", ""))
            if extracted.get("follow_up"):
                state["form_update"].update({"follow_up": extracted["follow_up"]})
            else:
                state["form_update"].update({"follow_up": result.get("next_action", "")})
            results.append(result)
        elif intent == "request_samples":
            product = extracted.get("product") or "requested product"
            quantity = int(extracted.get("quantity") or 1)
            results.append(self.request_samples(state["hcp_id"], product, quantity))
            state["form_update"].update({"samples_distributed": f"{quantity} {product} sample units"})
        elif intent == "compliance_check":
            results.append(self.compliance_check(state["message"]))
        else:
            form_update = state["form_update"]
            result = self.log_interaction(
                hcp_id=state["hcp_id"],
                channel=form_update.get("interaction_type", "Meeting"),
                objective=form_update.get("topics_discussed", "HCP discussion"),
                products_discussed=extracted.get("product", ""),
                notes=form_update.get("topics_discussed") or state["message"],
                sentiment=form_update.get("sentiment", "neutral"),
                next_action=form_update.get("follow_up", ""),
                follow_up_date=form_update.get("follow_up_date", ""),
            )
            state["interaction_id"] = result["interaction"]["id"]
            result["form_update"] = form_update
            results.append(result)

        state["tool_results"] = results
        return state

    def _respond(self, state: AgentState) -> AgentState:
        latest = state["tool_results"][-1] if state.get("tool_results") else {}
        if latest.get("tool") == "Log Interaction":
            state["reply"] = (
                "**Interaction logged successfully.** The details have been automatically populated "
                "from your summary. Would you like me to suggest a follow-up action?"
            )
        elif latest.get("tool") == "Edit Interaction":
            state["reply"] = "**Interaction updated.** I changed only the fields you corrected and kept the rest as-is."
        elif latest.get("tool") == "Summarize Interaction":
            state["reply"] = latest.get("summary", latest.get("message", "No interaction details are available to summarize."))
        elif latest.get("tool") == "Follow-up Suggestion":
            state["reply"] = latest.get("recommendations", latest.get("message", "No interaction details are available for follow-up suggestions."))
        elif latest.get("tool") == "LLM Extraction":
            state["reply"] = latest.get("message", "LLM extraction failed.")
        else:
            state["reply"] = latest.get("message", "Done. I updated the HCP record.")
        return state

    def _form_update(self, extracted: dict[str, Any], include_defaults: bool = True) -> dict[str, Any]:
        fields = {
            "hcp_name": extracted.get("hcp_name") or "",
            "hospital": extracted.get("hospital") or "",
            "interaction_type": extracted.get("interaction_type") or ("Meeting" if include_defaults else ""),
            "interaction_date": extracted.get("interaction_date") or "",
            "interaction_time": extracted.get("interaction_time") or "",
            "attendees": extracted.get("attendees") or "",
            "topics_discussed": extracted.get("topics_discussed") or "",
            "materials_shared": extracted.get("materials_shared") or "",
            "samples_distributed": extracted.get("samples_distributed") or "",
            "sentiment": extracted.get("sentiment") or "",
            "outcomes": extracted.get("outcomes") or "",
            "follow_up": extracted.get("follow_up") or extracted.get("follow_up_actions") or "",
            "follow_up_date": extracted.get("follow_up_date") or "",
        }
        cleaned = {}
        for key, value in fields.items():
            if value in (None, ""):
                continue
            if isinstance(value, str) and value.strip().lower() in {"null", "none", "not mentioned", "not specified"}:
                continue
            cleaned[key] = value.strip() if isinstance(value, str) else value
        if "sentiment" in cleaned and isinstance(cleaned["sentiment"], str):
            cleaned["sentiment"] = cleaned["sentiment"].lower()
        return cleaned

    def edit_interaction_tool(self, updates: dict[str, Any]) -> dict[str, Any]:
        changed = ", ".join(self._form_update(updates, include_defaults=False).keys()) or "requested fields"
        return {
            "tool": "Edit Interaction",
            "message": f"Updated {changed} on the visible form.",
            "form_update": self._form_update(updates, include_defaults=False),
        }

    def summarize_interaction_tool(self, current_form: dict[str, Any]) -> dict[str, Any]:
        cleaned = self._clean_current_form(current_form)
        if not cleaned:
            return {
                "tool": "Summarize Interaction",
                "message": "No current interaction details are available to summarize.",
                "summary": "No current interaction details are available to summarize.",
                "form_update": {},
            }

        fallback = "CRM Summary:\n" + "\n".join(f"- {key}: {value}" for key, value in cleaned.items())
        if self.llm:
            try:
                result = self.llm.invoke(
                    [
                        SystemMessage(
                            content=(
                                "Create a concise CRM-style summary using only the provided current form JSON. "
                                "Do not invent missing details. Return only the summary text."
                            )
                        ),
                        HumanMessage(content=json.dumps(cleaned)),
                    ]
                )
                summary = result.content.strip()
            except Exception:
                summary = fallback
        else:
            summary = fallback
        return {
            "tool": "Summarize Interaction",
            "message": "Generated CRM summary from the current form.",
            "summary": summary,
            "form_update": {},
        }

    def suggest_follow_up_tool(self, current_form: dict[str, Any]) -> dict[str, Any]:
        cleaned = self._clean_current_form(current_form)
        if not cleaned:
            return {
                "tool": "Follow-up Suggestion",
                "message": "No current interaction details are available for follow-up suggestions.",
                "recommendations": "No current interaction details are available for follow-up suggestions.",
                "form_update": {},
            }

        hcp = cleaned.get("HCP", "the HCP")
        follow_up = cleaned.get("Follow-up", "the next planned follow-up")
        topics = cleaned.get("Topics Discussed", "the discussed topic")
        sentiment = str(cleaned.get("Sentiment", "")).lower()
        fallback_lines = [
            "Recommended Follow-up Actions:",
            f"- Follow up with {hcp} {follow_up}",
            f"- Share additional information related to {topics}",
            "- Schedule a product clarification meeting",
        ]
        if sentiment == "negative":
            fallback_lines.append("- Reassess concerns and sentiment during the next visit")
        elif sentiment:
            fallback_lines.append("- Confirm whether the current sentiment remains unchanged during the next visit")
        fallback = "\n".join(fallback_lines)

        if self.llm:
            try:
                result = self.llm.invoke(
                    [
                        SystemMessage(
                            content=(
                                "Generate grounded CRM follow-up recommendations using only the provided current form JSON. "
                                "Do not invent doctor names, hospitals, products, dates, specialties, or prior context. "
                                "If the JSON includes HCP, use that exact HCP value and no other name. "
                                "If the JSON includes Hospital, use that exact Hospital value and no other hospital. "
                                "If the JSON includes Follow-up, use that exact follow-up timing and no other date. "
                                "If a field is missing, use generic wording like 'the HCP' instead of inventing a value. "
                                "Do not modify form state. Return only a short list titled 'Recommended Follow-up Actions:'."
                            )
                        ),
                        HumanMessage(content=json.dumps(cleaned)),
                    ]
                )
                recommendations = result.content.strip()
            except Exception:
                recommendations = fallback
        else:
            recommendations = fallback
        return {
            "tool": "Follow-up Suggestion",
            "message": "Generated grounded follow-up recommendations from the current form.",
            "recommendations": recommendations,
            "form_update": {},
        }

    def _clean_current_form(self, current_form: dict[str, Any]) -> dict[str, Any]:
        visible_fields = {
            "HCP": current_form.get("hcp_name"),
            "Hospital": current_form.get("hospital"),
            "Interaction Type": current_form.get("interaction_type"),
            "Date": current_form.get("interaction_date"),
            "Time": current_form.get("interaction_time"),
            "Attendees": current_form.get("attendees"),
            "Topics Discussed": current_form.get("topics_discussed"),
            "Sentiment": current_form.get("sentiment"),
            "Materials Shared": current_form.get("materials_shared"),
            "Samples Distributed": current_form.get("samples_distributed"),
            "Outcomes": current_form.get("outcomes"),
            "Follow-up": current_form.get("follow_up"),
        }
        return {key: value for key, value in visible_fields.items() if value not in (None, "")}

    def _summarize(self, notes: str) -> str:
        if self.llm:
            try:
                result = self.llm.invoke(
                    [
                        SystemMessage(content="Summarize this HCP interaction in one CRM-ready sentence."),
                        HumanMessage(content=notes),
                    ]
                )
                return result.content.strip()
            except Exception:
                pass
        clean = " ".join(notes.split())
        return clean[:180] + ("..." if len(clean) > 180 else "")

    def log_interaction(
        self,
        hcp_id: int,
        channel: str,
        objective: str,
        products_discussed: str,
        notes: str,
        sentiment: str = "neutral",
        next_action: str = "",
        follow_up_date: str = "",
    ) -> dict[str, Any]:
        interaction = Interaction(
            hcp_id=hcp_id,
            channel=channel,
            objective=objective,
            products_discussed=products_discussed,
            notes=notes,
            sentiment=sentiment,
            summary=self._summarize(notes),
            next_action=next_action,
            follow_up_date=follow_up_date,
        )
        self.db.add(interaction)
        self.db.commit()
        self.db.refresh(interaction)
        return {
            "tool": "Log Interaction",
            "message": f"Interaction #{interaction.id} logged with AI summary and extracted follow-up fields.",
            "interaction": self._interaction_dict(interaction),
        }

    def edit_interaction(self, interaction_id: int, updates: dict[str, Any]) -> dict[str, Any]:
        interaction = self.db.get(Interaction, interaction_id)
        if not interaction:
            return {"tool": "Edit Interaction", "message": "Interaction not found.", "interaction": None}

        allowed = InteractionUpdate.model_fields.keys()
        for key, value in updates.items():
            if key in allowed and value not in (None, ""):
                setattr(interaction, key, value)
        if updates.get("notes"):
            interaction.summary = self._summarize(str(updates["notes"]))
        self.db.commit()
        self.db.refresh(interaction)
        return {
            "tool": "Edit Interaction",
            "message": f"Interaction #{interaction.id} updated.",
            "interaction": self._interaction_dict(interaction),
        }

    def get_hcp_profile(self, hcp_id: int) -> dict[str, Any]:
        hcp = self.db.get(HCP, hcp_id)
        if not hcp:
            return {"tool": "Get HCP Profile", "message": "HCP not found."}
        return {
            "tool": "Get HCP Profile",
            "message": f"{hcp.name} is a {hcp.tier}-tier {hcp.specialty} HCP in {hcp.territory}.",
            "profile": {
                "id": hcp.id,
                "name": hcp.name,
                "specialty": hcp.specialty,
                "institution": hcp.institution,
                "tier": hcp.tier,
                "territory": hcp.territory,
                "preference": hcp.preference,
            },
        }

    def plan_follow_up(self, hcp_id: int, topic: str) -> dict[str, Any]:
        target_date = date.today() + timedelta(days=7)
        action = f"Follow up with the HCP on {topic or 'open clinical questions'} by {target_date}."
        return {"tool": "Plan Follow-Up", "message": action, "next_action": action, "follow_up_date": str(target_date)}

    def request_samples(self, hcp_id: int, product: str, quantity: int) -> dict[str, Any]:
        request = SampleRequest(hcp_id=hcp_id, product=product, quantity=quantity)
        self.db.add(request)
        self.db.commit()
        self.db.refresh(request)
        return {
            "tool": "Request Samples",
            "message": f"Queued {quantity} {product} sample units for approval workflow.",
            "sample_request": {"id": request.id, "product": product, "quantity": quantity, "status": request.status},
        }

    def compliance_check(self, claim_text: str) -> dict[str, Any]:
        risky_terms = ["guaranteed", "cure", "off-label", "100% safe", "no side effects"]
        hits = [term for term in risky_terms if term in claim_text.lower()]
        status = "needs_review" if hits else "approved_language"
        message = "Compliance review needed before sharing." if hits else "Language appears compliant for approved materials."
        return {"tool": "Compliance Check", "message": message, "status": status, "flags": hits}

    def _interaction_dict(self, interaction: Interaction) -> dict[str, Any]:
        return InteractionCreate.model_validate(interaction, from_attributes=True).model_dump() | {
            "id": interaction.id,
            "created_at": interaction.created_at,
            "updated_at": interaction.updated_at,
        }
