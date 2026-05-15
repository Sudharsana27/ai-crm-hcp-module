from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session

from .agent import HCPAgent
from .database import Base, engine, get_db, settings
from .models import HCP, Interaction
from .schemas import AgentResponse, ChatRequest, HCPRead, InteractionCreate, InteractionRead, InteractionUpdate, ToolDemoResponse

Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI-First CRM HCP Module")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok", "llm_model": settings.groq_model, "langgraph": "enabled"}


@app.get("/api/hcps", response_model=list[HCPRead])
def list_hcps(db: Session = Depends(get_db)):
    return db.scalars(select(HCP).order_by(HCP.name)).all()


@app.get("/api/interactions", response_model=list[InteractionRead])
def list_interactions(hcp_id: int | None = None, db: Session = Depends(get_db)):
    stmt = select(Interaction).order_by(Interaction.created_at.desc())
    if hcp_id:
        stmt = stmt.where(Interaction.hcp_id == hcp_id)
    return db.scalars(stmt).all()


@app.post("/api/interactions", response_model=InteractionRead)
def create_interaction(payload: InteractionCreate, db: Session = Depends(get_db)):
    if not db.get(HCP, payload.hcp_id):
        raise HTTPException(status_code=404, detail="HCP not found")
    agent = HCPAgent(db)
    result = agent.log_interaction(
        hcp_id=payload.hcp_id,
        channel=payload.channel,
        objective=payload.objective,
        products_discussed=payload.products_discussed,
        notes=payload.notes,
        sentiment=payload.sentiment,
        next_action=payload.next_action,
        follow_up_date=payload.follow_up_date,
    )
    return result["interaction"]


@app.patch("/api/interactions/{interaction_id}", response_model=InteractionRead)
def update_interaction(interaction_id: int, payload: InteractionUpdate, db: Session = Depends(get_db)):
    agent = HCPAgent(db)
    result = agent.edit_interaction(interaction_id, payload.model_dump(exclude_none=True))
    if not result.get("interaction"):
        raise HTTPException(status_code=404, detail="Interaction not found")
    return result["interaction"]


@app.post("/api/agent/chat", response_model=AgentResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db)):
    if not db.get(HCP, payload.hcp_id):
        raise HTTPException(status_code=404, detail="HCP not found")
    agent = HCPAgent(db)
    state = agent.invoke(payload.hcp_id, payload.message, payload.history, payload.current_form)
    interaction = None
    for result in state.get("tool_results", []):
        if result.get("interaction"):
            interaction = result["interaction"]
    return {
        "reply": state["reply"],
        "tool_results": state["tool_results"],
        "form_update": state.get("form_update", {}),
        "interaction": interaction,
    }


@app.post("/api/agent/tool-demo", response_model=ToolDemoResponse)
def tool_demo(hcp_id: int, db: Session = Depends(get_db)):
    if not db.get(HCP, hcp_id):
        raise HTTPException(status_code=404, detail="HCP not found")
    return {"results": HCPAgent(db).demo_all_tools(hcp_id)}
