# Multi-Agent Software Development Workflow

A local AI-assisted software development workflow with a Planner Agent, human plan approval,
Coding Agent, automated checks, and human code review.

**Frontend:** Streamlit  
**Backend:** FastAPI  
**Agent orchestration foundation:** LangGraph  
**Database:** SQLite (local file database)

This project is intended to be run and demonstrated on your own computer. There is no cloud
deployment setup or hosting requirement.


**Generated-project policy:** projects created by the agents are CLI-only, normally Python
command-line applications. The agents do not generate a web/GUI frontend, Streamlit app,
React app, HTML/CSS, or browser UI. This keeps generated output smaller and reduces LLM API
usage. The Streamlit dashboard described below is only the interface for this workflow itself.

## What is included

- Streamlit dashboard for creating and managing projects (workflow UI only; generated projects remain CLI-only).
- FastAPI backend exposing the workflow API.
- Planner Agent that generates a structured development plan.
- Human approval checkpoint before implementation.
- Coding Agent that generates files in a per-project workspace.
- Automated checks through a restricted command allowlist.
- Human review checkpoint to approve or request implementation changes.
- Workflow event history and generated-file browser.
- SQLite database for persistent project and workflow state.
- Example environment configuration and tests.

## Requirements

- Python 3.10 or newer.
- A Google Gemini API key from Google AI Studio.
- Internet access for LLM API calls.
- No database server required; SQLite is included with Python.
- No Node.js or Docker required.

## Setup on Windows (PowerShell)

Open PowerShell in the extracted project directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `.env` and add your Gemini API key. The project uses Gemini only:

```env
GEMINI_API_KEY=your_google_ai_studio_api_key
GEMINI_MODEL=gemini-3.6-flash
DATABASE_URL=sqlite:///./workflow.db
WORKSPACE_ROOT=./generated_projects
PLANNER_MAX_OUTPUT_TOKENS=2048
CODER_MAX_OUTPUT_TOKENS=8192
REPAIR_MAX_OUTPUT_TOKENS=6144
MAX_OUTPUT_RETRY_TOKENS=12288
```

Get an API key from [Google AI Studio](https://aistudio.google.com/apikey). The default model is configurable through `GEMINI_MODEL`. If that model is unavailable for your account, choose another Gemini model available to your API key.

The planner, coder, and repair calls use separate output budgets. These values are maximums, not targets. Gemini structured JSON output is enabled through native JSON-schema support. If a response is reported as truncated, the workflow makes one bounded retry with a larger output budget. It does not repeatedly retry quota, authentication, or unrelated errors.

The workflow database is stored locally in `workflow.db`. Generated projects also use SQLite by default. The automated test runner supplies a project-local SQLite database URL, so generated API tests do not connect to your local PostgreSQL server.

## Database setup

No separate database setup is needed. The workflow stores its state in `workflow.db` using SQLite. Each generated project defaults to a local SQLite database, and automated checks run with a separate SQLite database under that project's `.test-data/` directory. PostgreSQL is not required for the default workflow.

## Run locally

You need **two terminals**, both opened in the project root.

**Terminal 1 — start the FastAPI backend:**

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn backend.main:app --reload --reload-dir backend
```

Backend health check: http://127.0.0.1:8000/health  
API documentation: http://127.0.0.1:8000/docs

**Terminal 2 — start the Streamlit frontend:**

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run streamlit_app/app.py
```

Streamlit will print a local URL, normally http://localhost:8501. Open it in your browser.

## Run locally on Linux/macOS

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Terminal 1:

```bash
uvicorn backend.main:app --reload --reload-dir backend
```

Terminal 2:

```bash
streamlit run streamlit_app/app.py
```

## Try the workflow

1. Open the Streamlit page.
2. Enter a project name and describe the software you want to build.
3. Select the desired technology stack and generate a plan.
4. Review the Planner Agent's proposed architecture and tasks.
5. Approve the plan.
6. Run the Coding Agent.
7. Inspect generated files and automated check results.
8. Approve the implementation or request changes.

Generated projects are written under `generated_projects/`.

## Useful commands

```powershell
# Run tests
pytest

# Start backend
uvicorn backend.main:app --reload --reload-dir backend

# Start Streamlit UI
streamlit run streamlit_app/app.py
```

## Safety and current limitations

This is a local development MVP, not an unrestricted autonomous coding agent.

- File writes are confined to `WORKSPACE_ROOT`; path traversal is rejected.
- Only the configured allowlisted test commands are accepted by the command runner.
- Generated project database defaults are normalized to SQLite; automated checks receive an isolated project-local SQLite database URL.
- Generated code and checks execute on your local machine. Do not run untrusted generated code
  without adding proper sandbox isolation.
- Do not expose the local API or Streamlit server publicly.
- There is no cloud deployment, remote Git push, pull-request creation, or merge automation.
- Plan revision is recorded, but full plan regeneration after revision feedback still needs to
  be implemented.
- The human reviewer remains the final approval authority.
- Any success/accuracy/merge percentages discussed in project evaluation documents are targets,
  not measured results.

## Project structure

```text
multi-agent-dev-workflow/
├── backend/
│   ├── agents/
│   │   ├── planner/
│   │   ├── coder/
│   │   └── reviewer/
│   ├── api/
│   ├── database/
│   ├── execution/
│   ├── orchestration/
│   ├── main.py
│   ├── schemas.py
│   └── services.py
├── streamlit_app/
│   └── app.py
├── generated_projects/
├── docs/
├── tests/
├── .env.example
└── requirements.txt
```

## Tests

```powershell
pytest
```

The tests mock LLM calls where applicable and do not require an API key.
