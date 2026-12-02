from uuid import uuid4
from sqlalchemy.orm import Session
from backend.database.models import Project, WorkflowEvent
from backend.agents.planner.agent import create_plan
from backend.agents.coder.agent import implement_project
from backend.agents.reviewer.feedback_processor import normalize_feedback
from backend.execution.workspace import write_generated_files, list_project_files, read_project_file
from backend.execution.testing import run_checks
from backend.config import get_settings

def add_event(db: Session, project_id: str, stage: str, message: str, details: dict | None = None):
    db.add(WorkflowEvent(project_id=project_id, stage=stage, message=message, details=details or {}))
    db.commit()

def create_project(db: Session, payload):
    project_id = str(uuid4())
    # Generated deliverables are intentionally CLI-only to reduce LLM output
    # size and avoid spending tokens on frontend/UI code. The Streamlit dashboard
    # in this repository remains the workflow's own interface.
    requested_stack = payload.tech_stack or {}
    cli_stack = {
        "frontend": "None (CLI only)",
        "backend": "Python CLI",
        "database": requested_stack.get("database") or "SQLite",
    }
    cli_constraints = list(payload.constraints or [])
    cli_constraints.append(
        "GLOBAL POLICY: Generate a CLI-only application. Do not generate any web or GUI frontend."
    )
    project = Project(id=project_id, name=payload.name, user_story=payload.user_story,
        tech_stack=cli_stack, status="PLANNING", final_status="IN_PROGRESS")
    db.add(project); db.commit(); db.refresh(project)
    add_event(db, project_id, "PLANNING", "Planner Agent started.")
    try:
        plan = create_plan(payload.name, payload.user_story, cli_stack, cli_constraints)
        project.plan = plan.model_dump()
        project.status = "PLAN_REVIEW"
        db.commit()
        add_event(db, project_id, "PLAN_READY", "Development plan generated.", {"task_count": len(plan.tasks)})
    except Exception as exc:
        project.status = "FAILED"; project.final_status = "FAILED"; db.commit()
        add_event(db, project_id, "FAILED", "Planner Agent failed.", {"error": str(exc)})
        raise
    db.refresh(project)
    return project

def decide_plan(db: Session, project: Project, decision: str, feedback: str | None):
    if project.status != "PLAN_REVIEW":
        raise ValueError(f"Plan decision is not allowed while project status is {project.status}.")
    if decision == "approve":
        project.plan_approved = True; project.status = "PLAN_APPROVED"
        add_event(db, project.id, "PLAN_APPROVED", "Human approved the development plan.")
    elif decision == "revise":
        project.human_feedback = normalize_feedback(feedback); project.status = "PLAN_REVISION_REQUIRED"
        add_event(db, project.id, "PLAN_REVISION_REQUIRED", "Human requested plan revision.", {"feedback": feedback or ""})
    else:
        project.status = "CANCELLED"; project.final_status = "CANCELLED"
        add_event(db, project.id, "CANCELLED", "Human rejected the development plan.")
    db.commit(); db.refresh(project)
    return project

def run_implementation(db: Session, project: Project):
    if not project.plan_approved:
        raise ValueError("The development plan must be approved before implementation.")
    if project.status not in ("PLAN_APPROVED", "REVISION_REQUIRED"):
        raise ValueError(f"Implementation cannot run while project status is {project.status}.")
    if project.iteration_count >= get_settings().max_agent_iterations:
        raise ValueError("Maximum refinement iterations reached.")
    project.status = "IMPLEMENTATION"; project.iteration_count += 1; db.commit()
    add_event(db, project.id, "IMPLEMENTATION", "Coding Agent started.", {"iteration": project.iteration_count})
    try:
        result = implement_project(project.user_story, project.plan or {}, project.human_feedback)
        written = write_generated_files(project.id, [f.model_dump() for f in result.files])
        project.implementation_summary = result.summary
        project.test_results = run_checks(project.id, result.test_command)

        # Automatically give the Coding Agent a small number of targeted repair
        # attempts when compilation, application import, or tests fail.
        repair_limit = get_settings().max_test_repair_attempts
        for repair_number in range(1, repair_limit + 1):
            if project.test_results.get("passed"):
                break

            diagnostic = (
                f"Automated validation failed on repair attempt {repair_number}.\n"
                f"Stage: {project.test_results.get('stage', 'pytest')}\n"
                f"Return code: {project.test_results.get('return_code')}\n"
                f"STDOUT:\n{project.test_results.get('stdout', '')}\n"
                f"STDERR:\n{project.test_results.get('stderr', '')}\n\n"
                "Fix the root cause. Preserve working functionality and tests. "
                "Do not remove or skip failing tests."
            )

            # Give the repair call the generated Python source as context, while
            # keeping the prompt bounded to avoid sending large build artifacts.
            existing_files = {}
            total_chars = 0
            for relative_path in list_project_files(project.id):
                suffix = relative_path.lower()
                if not (
                    suffix.endswith(".py")
                    or suffix.endswith("requirements.txt")
                    or suffix.endswith(".env.example")
                    or suffix.endswith("pyproject.toml")
                ):
                    continue
                try:
                    content = read_project_file(project.id, relative_path)
                except (OSError, UnicodeDecodeError):
                    continue
                if total_chars + len(content) > 45000:
                    continue
                existing_files[relative_path] = content
                total_chars += len(content)

            add_event(
                db, project.id, "AUTO_REPAIR",
                "Automated validation failed; Coding Agent is attempting a targeted repair.",
                {"attempt": repair_number, "stage": project.test_results.get("stage", "pytest")}
            )

            result = implement_project(
                project.user_story,
                project.plan or {},
                diagnostic,
                existing_files=existing_files,
            )
            newly_written = write_generated_files(
                project.id, [f.model_dump() for f in result.files]
            )
            written = sorted(set(written + newly_written))
            project.implementation_summary = result.summary
            project.test_results = run_checks(project.id, result.test_command)

        project.status = "REVIEW_PENDING"; project.review_status = "pending"; project.human_feedback = None
        db.commit()
        add_event(db, project.id, "TESTING", "Automated checks completed.", project.test_results)
        add_event(db, project.id, "REVIEW_PENDING", "Implementation ready for human review.", {"files": written})
    except Exception as exc:
        project.status = "FAILED"; project.final_status = "FAILED"; db.commit()
        add_event(db, project.id, "FAILED", "Coding Agent failed.", {"error": str(exc)})
        raise
    db.refresh(project)
    return project

def submit_review(db: Session, project: Project, decision: str, feedback: str | None):
    if project.status != "REVIEW_PENDING":
        raise ValueError(f"Review is not allowed while project status is {project.status}.")
    project.review_status = decision
    if decision == "approve":
        project.status = "APPROVED"; project.final_status = "APPROVED"
        add_event(db, project.id, "APPROVED", "Human approved the implementation.")
    elif decision == "request_changes":
        project.human_feedback = normalize_feedback(feedback); project.status = "REVISION_REQUIRED"
        add_event(db, project.id, "REVISION_REQUIRED", "Human requested implementation changes.", {"feedback": feedback or ""})
    elif decision == "revise_plan":
        project.human_feedback = normalize_feedback(feedback); project.status = "PLAN_REVISION_REQUIRED"
        add_event(db, project.id, "PLAN_REVISION_REQUIRED", "Human requested architectural/plan revision.", {"feedback": feedback or ""})
    else:
        project.status = "REJECTED"; project.final_status = "REJECTED"
        add_event(db, project.id, "REJECTED", "Human rejected the implementation.", {"feedback": feedback or ""})
    db.commit(); db.refresh(project)
    return project
