# Architecture

User story → Planner Agent → Pydantic plan validation → human plan approval
→ Coding Agent → guarded workspace writes → allowlisted test runner
→ human review → approval or refinement loop.

FastAPI exposes APIs. Planner and Coding Agents use structured LLM outputs.
SQLAlchemy persists projects and event history in the local SQLite workflow database by default. Generated applications also default to SQLite, and automated checks receive a per-project SQLite database URL. Streamlit is the human control surface.
Plan approval is required before coding; human review is required after coding.

Security: generated file paths are confined to each project workspace. The command
runner accepts only a short allowlist and uses shell=False. This is not a full
sandbox: generated code runs locally. For untrusted code, use a disposable container
and restrict CPU, memory, network, processes and mounted paths.
