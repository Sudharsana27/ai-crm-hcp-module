# AI-First CRM HCP Log Interaction Module

Round 1 assignment implementation for an AI-first CRM module focused on the Healthcare Professional (HCP) Log Interaction screen.

The final workflow is AI-first:

- The user interacts through the AI Assistant chat panel.
- The left-side CRM form is read-only during the demo.
- LangGraph tools extract, edit, summarize, and suggest follow-ups from chat.
- Redux receives `form_update` from the backend and automatically re-renders the form.

## Requirement Coverage

- React frontend with Redux Toolkit state management
- Python FastAPI backend
- LangGraph agent workflow
- Groq LLM integration through `langchain-groq`
- SQL persistence through SQLAlchemy
- Inter font
- AI-controlled Log HCP Interaction screen
- LangGraph tools:
  - Log Interaction
  - Edit Interaction
  - Summarize Interaction
  - Follow-up Suggestion
  - Request Samples
  - Compliance Check
  - Get HCP Profile

## Project Structure

```text
backend/
  app/
    agent.py          LangGraph workflow, Groq routing, and tool implementations
    database.py       SQLAlchemy database and environment setup
    main.py           FastAPI routes
    models.py         SQLAlchemy models
    schemas.py        Pydantic request/response schemas
    seed.py           Demo HCP data loader
  requirements.txt
  .env.example
frontend/
  src/
    components/
      AiDrivenForm.jsx     Read-only CRM form driven by Redux
      AssistantPanel.jsx   Chat panel that sends prompt + current form state
    store/
      crmSlice.js          Redux async thunks and form synchronization
      store.js
    App.jsx
    main.jsx
    styles.css
  package.json
```

## Backend Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python -m app.seed
uvicorn app.main:app --reload --port 8002
```

Set your Groq key in `backend/.env`:

```env
GROQ_API_KEY=your_groq_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```

The assignment document originally mentioned `gemma2-9b-it`, but Groq may reject it as decommissioned. This project uses `llama-3.3-70b-versatile` for live Groq calls.

The default database URL uses SQLite for easy local review:

```text
sqlite:///./crm_hcp.db
```

For Postgres or MySQL, replace `DATABASE_URL` in `.env`, for example:

```text
postgresql+psycopg://user:password@localhost:5432/hcp_crm
mysql+pymysql://user:password@localhost:3306/hcp_crm
```

## Frontend Setup

Create `frontend/.env`:

```env
VITE_API_BASE=http://127.0.0.1:8002/api
```

Then run:

```bash
cd frontend
npm install
npm run dev
```

Open:

```text
http://localhost:5173
```

## Demo Flow

Use the AI Assistant chat. Do not manually type into the left CRM form.

Example log prompt:

```text
Today I met Dr. John at Apollo Hospital. We discussed diabetes medicine. The sentiment was positive. I shared brochures. Follow up next Friday.
```

Expected form updates:

- HCP Name: Dr. John
- Hospital: Apollo Hospital
- Topics Discussed: diabetes medicine
- Sentiment: positive
- Materials Shared: brochures
- Follow-up: next Friday

Example edit prompt:

```text
Correction: sentiment was negative and doctor name is Dr. Smith.
```

Expected behavior: only HCP name and sentiment update. Other form fields remain unchanged.

Example summarize prompt:

```text
Summarize this interaction in CRM format.
```

Expected behavior: the Summarize Interaction tool reads the current form state and returns a CRM summary without changing the form or logging a new interaction.

Example follow-up prompt:

```text
Suggest follow-up actions.
```

Expected behavior: the Follow-up Suggestion tool uses only the current form state and does not invent names, hospitals, products, or dates.

## API Highlights

- `GET /api/health`
- `GET /api/hcps`
- `GET /api/interactions`
- `POST /api/interactions`
- `PATCH /api/interactions/{interaction_id}`
- `POST /api/agent/chat`
- `POST /api/agent/tool-demo`

## Video Demo Checklist

For the recording, show:

1. The split-screen UI: read-only CRM form on the left and AI Assistant on the right.
2. A log prompt that auto-populates the left form.
3. An edit prompt that partially updates only selected fields.
4. A summarize prompt that returns a CRM summary without changing the form.
5. A follow-up suggestion prompt grounded in the current form state.
6. A short code walkthrough of:
   - `backend/app/agent.py`
   - `backend/app/main.py`
   - `frontend/src/store/crmSlice.js`
   - `frontend/src/components/AssistantPanel.jsx`
   - `frontend/src/components/AiDrivenForm.jsx`

## Notes

The backend attempts Groq first. If Groq blocks network access locally, the LangGraph flow uses a conservative no-hallucination fallback so the UI remains demoable. With working Groq access, structured extraction is handled by the configured Groq model.
