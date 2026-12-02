import json
import os
from typing import Any

import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
st.set_page_config(page_title="Multi-Agent Dev Workflow", page_icon="🤖", layout="wide")


def api_request(method: str, path: str, **kwargs: Any) -> Any:
    url = f"{API_BASE_URL}{path}"
    try:
        response = requests.request(method, url, timeout=180, **kwargs)
        if not response.ok:
            try:
                detail = response.json().get("detail", response.text)
            except ValueError:
                detail = response.text
            st.error(f"API error ({response.status_code}): {detail}")
            return None
        if response.status_code == 204:
            return {}
        return response.json()
    except requests.RequestException as exc:
        st.error(
            f"Cannot connect to the backend at {API_BASE_URL}. "
            "Start the FastAPI server in another terminal, then refresh this page. "
            f"Details: {exc}"
        )
        return None


def status_badge(status: str) -> None:
    st.caption(f"Status: **{status.replace('_', ' ').title()}**")


def render_plan(plan: dict[str, Any]) -> None:
    st.subheader("Development plan")
    st.markdown(f"**Problem summary:** {plan.get('problem_summary', '—')}")
    st.markdown(f"**Architecture:** {plan.get('architecture', '—')}")
    with st.expander("Technology stack", expanded=True):
        st.json(plan.get("technology_stack", {}))
    with st.expander("Requirements"):
        st.markdown("**Functional**")
        for item in plan.get("functional_requirements", []):
            st.write(f"- {item}")
        st.markdown("**Non-functional**")
        for item in plan.get("non_functional_requirements", []):
            st.write(f"- {item}")
    with st.expander("Project structure"):
        for item in plan.get("project_structure", []):
            st.code(item, language="text")
    with st.expander("Tasks", expanded=True):
        for task in plan.get("tasks", []):
            st.markdown(f"**{task.get('id', '')}. {task.get('name', 'Task')}**")
            st.write(task.get("description", ""))
            if task.get("dependencies"):
                st.caption("Dependencies: " + ", ".join(task["dependencies"]))
            for criterion in task.get("acceptance_criteria", []):
                st.write(f"- {criterion}")
    with st.expander("Database, APIs, testing and edge cases"):
        for heading, key in [
            ("Database design", "database_design"),
            ("API design", "api_design"),
            ("Testing strategy", "testing_strategy"),
            ("Edge cases", "edge_cases"),
            ("Acceptance criteria", "acceptance_criteria"),
        ]:
            st.markdown(f"**{heading}**")
            for item in plan.get(key, []):
                st.write(f"- {item}")


def show_project(project: dict[str, Any]) -> None:
    project_id = project["id"]
    st.divider()
    st.header(project.get("name", "Project"))
    status_badge(project.get("status", "UNKNOWN"))
    st.caption(f"Project ID: `{project_id}`")
    st.markdown("**User story**")
    st.write(project.get("user_story", ""))

    plan = project.get("plan")
    if plan:
        render_plan(plan)

    status = project.get("status")
    if status == "PLAN_REVIEW":
        st.subheader("Human plan approval")
        feedback = st.text_area("Revision feedback (required only if revising)", key=f"plan_feedback_{project_id}")
        c1, c2, c3 = st.columns(3)
        if c1.button("Approve plan", type="primary", key=f"approve_plan_{project_id}"):
            result = api_request("POST", f"/api/projects/{project_id}/plan/decision",
                                 json={"decision": "approve"})
            if result:
                st.rerun()
        if c2.button("Request plan revision", key=f"revise_plan_{project_id}"):
            if not feedback.strip():
                st.warning("Please enter feedback for the Planner Agent.")
            else:
                result = api_request("POST", f"/api/projects/{project_id}/plan/decision",
                                     json={"decision": "revise", "feedback": feedback})
                if result:
                    st.info("Revision has been recorded. Full plan regeneration is not implemented yet.")
                    st.rerun()
        if c3.button("Reject plan", key=f"reject_plan_{project_id}"):
            result = api_request("POST", f"/api/projects/{project_id}/plan/decision",
                                 json={"decision": "reject"})
            if result:
                st.rerun()

    if status in ("PLAN_APPROVED", "REVISION_REQUIRED"):
        st.subheader("Implementation")
        st.info("The Coding Agent will generate project files and run the configured checks locally.")
        if st.button("Run Coding Agent", type="primary", key=f"run_impl_{project_id}"):
            with st.spinner("Coding Agent is generating files and running checks..."):
                result = api_request("POST", f"/api/projects/{project_id}/implementation/run")
            if result:
                st.rerun()

    if project.get("implementation_summary"):
        st.subheader("Implementation summary")
        st.write(project["implementation_summary"])
    if project.get("test_results") is not None:
        st.subheader("Automated check results")
        st.json(project["test_results"])

    if status == "REVIEW_PENDING":
        st.subheader("Human code review")
        feedback = st.text_area("Review feedback", key=f"review_feedback_{project_id}")
        c1, c2, c3, c4 = st.columns(4)
        if c1.button("Approve implementation", type="primary", key=f"approve_review_{project_id}"):
            result = api_request("POST", f"/api/projects/{project_id}/review",
                                 json={"decision": "approve"})
            if result:
                st.rerun()
        if c2.button("Request code changes", key=f"request_changes_{project_id}"):
            if not feedback.strip():
                st.warning("Please describe the changes required.")
            else:
                result = api_request("POST", f"/api/projects/{project_id}/review",
                                     json={"decision": "request_changes", "feedback": feedback})
                if result:
                    st.rerun()
        if c3.button("Revise plan", key=f"review_revise_plan_{project_id}"):
            if not feedback.strip():
                st.warning("Please describe why the plan needs revision.")
            else:
                result = api_request("POST", f"/api/projects/{project_id}/review",
                                     json={"decision": "revise_plan", "feedback": feedback})
                if result:
                    st.rerun()
        if c4.button("Reject", key=f"reject_review_{project_id}"):
            result = api_request("POST", f"/api/projects/{project_id}/review",
                                 json={"decision": "reject", "feedback": feedback})
            if result:
                st.rerun()

    with st.expander("Generated project files"):
        file_data = api_request("GET", f"/api/projects/{project_id}/files")
        files = (file_data or {}).get("files", [])
        if not files:
            st.caption("No generated files yet.")
        else:
            selected = st.selectbox("Choose a file", files, key=f"file_select_{project_id}")
            if selected:
                content_data = api_request(
                    "GET", f"/api/projects/{project_id}/files/{selected}"
                )
                if content_data:
                    st.code(content_data.get("content", ""), language="text")

    with st.expander("Workflow event history"):
        events = api_request("GET", f"/api/projects/{project_id}/events") or []
        if events:
            for event in reversed(events):
                st.markdown(f"**{event['stage']}** · {event['created_at']}")
                st.write(event["message"])
                if event.get("details"):
                    st.json(event["details"])
                st.divider()
        else:
            st.caption("No events recorded yet.")


st.title("🤖 Multi-Agent Software Development Workflow")
st.write("Create a project, review the AI-generated plan, approve implementation, and inspect the generated files — all running locally.")
with st.sidebar:
    st.subheader("Local backend")
    st.code(API_BASE_URL)
    health = api_request("GET", "/health")
    if health:
        st.success("Backend connected")
    st.caption("Run the FastAPI backend in a separate terminal.")

tab_new, tab_projects = st.tabs(["Create project", "Projects"])

with tab_new:
    st.subheader("Describe what you want to build")
    with st.form("create_project_form"):
        name = st.text_input("Project name", placeholder="e.g. Personal Expense Tracker")
        story = st.text_area(
            "User story / requirements",
            height=180,
            placeholder="As a user, I want to ... so that ... Include important features and expected behavior.",
        )
        st.info("Generated projects use a CLI-only interface to reduce API usage. No web or GUI frontend is generated.")
        col1, col2 = st.columns(2)
        backend = col1.text_input("Application type", value="Python CLI", disabled=True)
        database = col2.text_input("Database", value="SQLite")
        constraints_text = st.text_area(
            "Constraints (one per line)",
            placeholder="Must run locally\nUse a clean modular structure",
        )
        submitted = st.form_submit_button("Generate development plan", type="primary")
    if submitted:
        if len(name.strip()) < 2 or len(story.strip()) < 20:
            st.warning("Enter a project name and a user story with at least 20 characters.")
        else:
            payload = {
                "name": name.strip(),
                "user_story": story.strip(),
                "tech_stack": {
                    "frontend": "None (CLI only)",
                    "backend": backend.strip(),
                    "database": database.strip() or "SQLite",
                },
                "constraints": [line.strip() for line in constraints_text.splitlines() if line.strip()],
            }
            with st.spinner("Planner Agent is preparing the development plan..."):
                created = api_request("POST", "/api/projects", json=payload)
            if created:
                st.session_state["selected_project_id"] = created["id"]
                st.success("Development plan generated.")
                st.rerun()

with tab_projects:
    projects = api_request("GET", "/api/projects")
    if projects is None:
        st.stop()
    if not projects:
        st.info("No projects yet. Create your first project in the Create project tab.")
    else:
        labels = {f"{p['name']} · {p['status']} · {p['id'][:8]}": p["id"] for p in projects}
        selected_label = st.selectbox(
            "Select a project",
            list(labels.keys()),
            index=next(
                (i for i, value in enumerate(labels.values())
                 if value == st.session_state.get("selected_project_id")),
                0,
            ),
        )
        selected_id = labels[selected_label]
        st.session_state["selected_project_id"] = selected_id
        current = api_request("GET", f"/api/projects/{selected_id}")
        if current:
            show_project(current)
