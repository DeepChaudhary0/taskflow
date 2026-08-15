"""
TaskFlow backend entry point.
Author: Deep Chaudhary (c) 2026. All Rights Reserved.

Run with:
    uvicorn main:app --reload --port 8000

Exposes the API at http://127.0.0.1:8000 for the static frontend served
separately (e.g. `python -m http.server 5500 --directory frontend`).
"""
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import crud
import models
import schemas
from ai_parser import parse_task_description
from algorithms import binary_search, insertion_sort, linear_search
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

PRIORITY_RANK = {"low": 1, "medium": 2, "high": 3}


@app.on_event("startup")
def on_startup():
    db = SessionLocal()
    try:
        seed_if_empty(db)
    finally:
        db.close()


def _task_record(task: models.Task) -> dict:
    """Flatten a Task ORM row (plus its joined project name) into a plain
    dict so the hand-rolled algorithms can operate on it via `record[key]`.
    """
    return {
        "id": task.id,
        "title": task.title,
        "priority": task.priority,
        "due_date": task.due_date,
        "project_id": task.project_id,
        "project_name": task.project.name if task.project else None,
        "priority_rank": PRIORITY_RANK.get(task.priority, 0),
    }


# ---------------------------------------------------------------------------
# Tasks — static sub-paths (/search, /quick-add) are declared before the
# dynamic /tasks/{task_id} routes so they aren't swallowed by it.
# ---------------------------------------------------------------------------

@app.get("/tasks/search", response_model=schemas.TaskOut)
def search_tasks(
    title: str = Query(..., min_length=1),
    algo: str = Query("binary", pattern="^(binary|linear)$"),
    db: Session = Depends(get_db),
):
    tasks = crud.get_tasks(db)
    index = [{"id": t.id, "title": t.title} for t in tasks]

    if algo == "binary":
        insertion_sort(index, "title")
        found_at = binary_search(index, title, "title")
    else:
        found_at = linear_search(index, title, "title")

    if found_at == -1:
        raise HTTPException(
            status_code=404, detail=f"No task found with title '{title}'"
        )

    task = crud.get_task(db, index[found_at]["id"])
    return crud.task_to_out(task)


@app.post("/tasks/quick-add", response_model=schemas.TaskOut, status_code=201)
def quick_add_task(payload: schemas.QuickAddCreate, db: Session = Depends(get_db)):
    project = crud.get_project(db, payload.project_id)
    if project is None:
        # Quick Add treats a dangling project_id as a validation failure
        # (422), unlike the plain task-CRUD routes which 404 on a missing
        # resource — this matches the spec's quick-add acceptance criteria.
        raise HTTPException(
            status_code=422,
            detail=f"project_id {payload.project_id} does not reference an existing project",
        )

    parsed_raw = parse_task_description(payload.description)
    try:
        parsed = schemas.QuickAddParsed(**parsed_raw)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    task = crud.create_task_from_parsed(db, parsed, payload.project_id)
    return crud.task_to_out(task)


# ---------------------------------------------------------------------------
# Tasks — collection and item routes
# ---------------------------------------------------------------------------

@app.get("/tasks", response_model=list[schemas.TaskOut])
def list_tasks(
    sort: Optional[str] = Query(None, pattern="^(priority)$"),
    db: Session = Depends(get_db),
):
    tasks = crud.get_tasks(db)
    records = [_task_record(t) for t in tasks]
    if sort == "priority":
        insertion_sort(records, "priority_rank")
    return records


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
