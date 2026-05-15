import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000/api";

async function api(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "API request failed");
  }
  return response.json();
}

export const fetchHcps = createAsyncThunk("crm/fetchHcps", () => api("/hcps"));

export const fetchInteractions = createAsyncThunk("crm/fetchInteractions", (hcpId) =>
  api(`/interactions${hcpId ? `?hcp_id=${hcpId}` : ""}`)
);

export const createInteraction = createAsyncThunk("crm/createInteraction", (payload) =>
  api("/interactions", { method: "POST", body: JSON.stringify(payload) })
);

export const updateInteraction = createAsyncThunk("crm/updateInteraction", ({ id, changes }) =>
  api(`/interactions/${id}`, { method: "PATCH", body: JSON.stringify(changes) })
);

export const sendChat = createAsyncThunk("crm/sendChat", (payload) =>
  api("/agent/chat", { method: "POST", body: JSON.stringify(payload) })
);

export const runToolDemo = createAsyncThunk("crm/runToolDemo", (hcpId) =>
  api(`/agent/tool-demo?hcp_id=${hcpId}`, { method: "POST" })
);

const initialState = {
  hcps: [],
  selectedHcpId: null,
  interactions: [],
  chat: [],
  toolResults: [],
  formDraft: {
    hcp_name: "",
    hospital: "",
    interaction_type: "Meeting",
    interaction_date: "",
    interaction_time: "",
    attendees: "",
    topics_discussed: "",
    materials_shared: "",
    samples_distributed: "",
    sentiment: "",
    outcomes: "",
    follow_up: "",
    follow_up_date: "",
  },
  status: "idle",
  error: "",
};

const crmSlice = createSlice({
  name: "crm",
  initialState,
  reducers: {
    selectHcp(state, action) {
      state.selectedHcpId = action.payload;
      state.chat = [];
      state.toolResults = [];
    },
    addUserMessage(state, action) {
      state.chat.push({ role: "user", content: action.payload });
    },
    resetInteractionForm(state) {
      state.formDraft = initialState.formDraft;
      state.chat = [];
      state.toolResults = [];
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchHcps.fulfilled, (state, action) => {
        state.hcps = action.payload;
        state.selectedHcpId = state.selectedHcpId || action.payload[0]?.id || null;
      })
      .addCase(fetchInteractions.fulfilled, (state, action) => {
        state.interactions = action.payload;
      })
      .addCase(createInteraction.fulfilled, (state, action) => {
        state.interactions.unshift(action.payload);
      })
      .addCase(updateInteraction.fulfilled, (state, action) => {
        const index = state.interactions.findIndex((item) => item.id === action.payload.id);
        if (index >= 0) state.interactions[index] = action.payload;
      })
      .addCase(sendChat.fulfilled, (state, action) => {
        state.chat.push({ role: "assistant", content: action.payload.reply });
        state.toolResults = action.payload.tool_results;
        state.formDraft = { ...state.formDraft, ...(action.payload.form_update || {}) };
        if (action.payload.interaction) state.interactions.unshift(action.payload.interaction);
      })
      .addCase(runToolDemo.fulfilled, (state, action) => {
        state.toolResults = action.payload.results;
        const logged = action.payload.results.find((result) => result.interaction)?.interaction;
        if (logged) state.interactions.unshift(logged);
      })
      .addMatcher(
        (action) => action.type.startsWith("crm/") && action.type.endsWith("/pending"),
        (state) => {
          state.status = "loading";
          state.error = "";
        }
      )
      .addMatcher(
        (action) => action.type.startsWith("crm/") && action.type.endsWith("/rejected"),
        (state, action) => {
          state.status = "error";
          state.error = action.error.message;
        }
      )
      .addMatcher(
        (action) => action.type.startsWith("crm/") && action.type.endsWith("/fulfilled"),
        (state) => {
          state.status = "idle";
        }
      );
  },
});

export const { selectHcp, addUserMessage, resetInteractionForm } = crmSlice.actions;
export default crmSlice.reducer;
