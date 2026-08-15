"""
TaskFlow backend entry point.

Run with:
    uvicorn main:app --reload --port 8000

Exposes the API at http://127.0.0.1:8000 for the static frontend served
separately (e.g. `python -m http.server 5500 --directory frontend`).
"""
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import crud
import schemas
from database import Base, SessionLocal, engine
from dependencies import get_db
from middleware import RequestLoggingMiddleware
from seed import seed_if_empty

# Auto-create tables (and the taskflow.db file) on startup if missing.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="TaskFlow API")

app.add_middleware(RequestLoggingMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)


@app.on_event("startup")
def on_startup():
    db = SessionLocal()
    try:
        seed_if_empty(db)
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Tasks
# ---------------------------------------------------------------------------

@app.get("/tasks", response_model=list[schemas.TaskOut])
def list_tasks(db: Session = Depends(get_db)):
    return [crud.task_to_out(t) for t in crud.get_tasks(db)]


@app.get("/tasks/{task_id}", response_model=schemas.TaskOut)
def get_task(task_id: int, db: Session = Depends(get_db)):
    task = crud.get_task(db, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return crud.task_to_out(task)


@app.post("/tasks", response_model=schemas.TaskOut, status_code=201)
def create_task(task: schemas.TaskCreate, db: Session = Depends(get_db)):
    project = crud.get_project(db, task.project_id)
    if project is None:
        raise HTTPException(
            status_code=404, detail=f"Project {task.project_id} does not exist"
        )
    db_task = crud.create_task(db, task)
    return crud.task_to_out(db_task)


@app.put("/tasks/{task_id}", response_model=schemas.TaskOut)
def update_task(task_id: int, updates: schemas.TaskUpdate, db: Session = Depends(get_db)):
    project = crud.get_project(db, updates.project_id)
    if project is None:
        raise HTTPException(
            status_code=404, detail=f"Project {updates.project_id} does not exist"
        )
    task = crud.update_task(db, task_id, updates)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return crud.task_to_out(task)


@app.delete("/tasks/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db)):
    deleted = crud.delete_task(db, task_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"detail": f"Task {task_id} deleted successfully", "id": task_id}


# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------

@app.get("/projects", response_model=list[schemas.ProjectOut])
def list_projects(db: Session = Depends(get_db)):
    return crud.get_projects(db)


@app.get("/projects/stats", response_model=schemas.StatsOut)
def project_stats(db: Session = Depends(get_db)):
    overall = crud.get_overall_stats(db)
    projects = crud.get_project_stats(db)
    return {**overall, "projects": projects}


@app.post("/projects", response_model=schemas.ProjectOut, status_code=201)
def create_project(project: schemas.ProjectCreate, db: Session = Depends(get_db)):
    owner = crud.get_user(db, project.owner_id)
    if owner is None:
        raise HTTPException(
            status_code=404, detail=f"User {project.owner_id} does not exist"
        )
    return crud.create_project(db, project)


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

@app.get("/users", response_model=list[schemas.UserOut])
def list_users(db: Session = Depends(get_db)):
    return crud.get_users(db)


@app.post("/users", response_model=schemas.UserOut, status_code=201)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    if crud.get_user_by_email(db, user.email) is not None:
        raise HTTPException(
            status_code=409, detail=f"Email '{user.email}' is already registered"
        )
    try:
        return crud.create_user(db, user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409, detail=f"Email '{user.email}' is already registered"
        )
