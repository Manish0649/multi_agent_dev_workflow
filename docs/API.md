# API reference

Base URL: `http://127.0.0.1:8000`

- `POST /api/projects` — create project and generate plan.
- `GET /api/projects` — list projects.
- `GET /api/projects/{id}` — project state and plan.
- `POST /api/projects/{id}/plan/decision` — approve, revise or reject.
- `POST /api/projects/{id}/implementation/run` — run coder and checks.
- `POST /api/projects/{id}/review` — approve, request_changes, reject, revise_plan.
- `GET /api/projects/{id}/files` — list generated files.
- `GET /api/projects/{id}/files/{relative_path}` — read generated file.
- `GET /api/projects/{id}/events` — workflow history.
- `GET /health` — health check.

Example create body:
```json
{
  "name": "Task Manager",
  "user_story": "Build a task manager with authentication and task CRUD.",
  "tech_stack": {"frontend": "React", "backend": "FastAPI", "database": "SQLite"},
  "constraints": ["Use REST APIs"]
}
```
Plan decision body: `{"decision":"approve"}`.
Review body: `{"decision":"request_changes","feedback":"Validate blank task titles."}`.
