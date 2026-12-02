from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database.db import get_db
from backend.database.models import Project, WorkflowEvent
from backend.schemas import ProjectCreate, PlanDecision, ReviewDecision, ProjectResponse
from backend.services import create_project, decide_plan, run_implementation, submit_review
from backend.execution.workspace import list_project_files, read_project_file

router = APIRouter(prefix="/api/projects", tags=["projects"])

def get_project_or_404(db: Session, project_id: str) -> Project:
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project

@router.post("", response_model=ProjectResponse, status_code=201)
def create(payload: ProjectCreate, db: Session = Depends(get_db)):
    try:
        return create_project(db, payload)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

@router.get("", response_model=list[ProjectResponse])
def list_projects(db: Session = Depends(get_db)):
    return db.query(Project).order_by(Project.created_at.desc()).all()

@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: str, db: Session = Depends(get_db)):
    return get_project_or_404(db, project_id)

@router.post("/{project_id}/plan/decision", response_model=ProjectResponse)
def plan_decision(project_id: str, payload: PlanDecision, db: Session = Depends(get_db)):
    try:
        return decide_plan(db, get_project_or_404(db, project_id), payload.decision, payload.feedback)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

@router.post("/{project_id}/implementation/run", response_model=ProjectResponse)
def implementation(project_id: str, db: Session = Depends(get_db)):
    try:
        return run_implementation(db, get_project_or_404(db, project_id))
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

@router.post("/{project_id}/review", response_model=ProjectResponse)
def review(project_id: str, payload: ReviewDecision, db: Session = Depends(get_db)):
    try:
        return submit_review(db, get_project_or_404(db, project_id), payload.decision, payload.feedback)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

@router.get("/{project_id}/files")
def files(project_id: str, db: Session = Depends(get_db)):
    get_project_or_404(db, project_id)
    return {"files": list_project_files(project_id)}

@router.get("/{project_id}/files/{file_path:path}")
def file_content(project_id: str, file_path: str, db: Session = Depends(get_db)):
    get_project_or_404(db, project_id)
    try:
        return {"path": file_path, "content": read_project_file(project_id, file_path)}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="File not found.")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

@router.get("/{project_id}/events")
def events(project_id: str, db: Session = Depends(get_db)):
    get_project_or_404(db, project_id)
    rows = db.query(WorkflowEvent).filter_by(project_id=project_id).order_by(WorkflowEvent.id).all()
    return [{"id": e.id, "stage": e.stage, "message": e.message, "details": e.details,
             "created_at": e.created_at.isoformat()} for e in rows]
