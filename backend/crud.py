"""Database access functions used by the API layer."""
from sqlalchemy import case, func
from sqlalchemy.orm import Session

import models
import schemas


# ---------- Users ----------

def create_user(db: Session, user: schemas.UserCreate) -> models.User:
    db_user = models.User(name=user.name, email=user.email)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def get_users(db: Session):
    return db.query(models.User).all()


def get_user(db: Session, user_id: int) -> models.User | None:
    return db.query(models.User).filter(models.User.id == user_id).first()


def get_user_by_email(db: Session, email: str) -> models.User | None:
    return db.query(models.User).filter(models.User.email == email).first()


# ---------- Projects ----------

def create_project(db: Session, project: schemas.ProjectCreate) -> models.Project:
    db_project = models.Project(name=project.name, owner_id=project.owner_id)
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    return db_project


def get_projects(db: Session):
    return db.query(models.Project).order_by(models.Project.id).all()


def get_project(db: Session, project_id: int) -> models.Project | None:
    return db.query(models.Project).filter(models.Project.id == project_id).first()


# ---------- Tasks ----------

def create_task(db: Session, task: schemas.TaskCreate) -> models.Task:
    db_task = models.Task(
        title=task.title,
        priority=task.priority,
        due_date=task.due_date,
        project_id=task.project_id,
    )
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


def create_task_from_parsed(
    db: Session, parsed: schemas.QuickAddParsed, project_id: int
) -> models.Task:
    db_task = models.Task(
        title=parsed.title,
        priority=parsed.priority,
        due_date=parsed.due_date_hint,
        project_id=project_id,
    )
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


def get_tasks(db: Session):
    return db.query(models.Task).order_by(models.Task.id).all()


def get_task(db: Session, task_id: int) -> models.Task | None:
    return db.query(models.Task).filter(models.Task.id == task_id).first()


def update_task(db: Session, task_id: int, updates: schemas.TaskUpdate) -> models.Task | None:
    db_task = get_task(db, task_id)
    if db_task is None:
        return None
    db_task.title = updates.title
    db_task.priority = updates.priority
    db_task.due_date = updates.due_date
    db_task.project_id = updates.project_id
    db.commit()
    db.refresh(db_task)
    return db_task


def delete_task(db: Session, task_id: int) -> bool:
    db_task = get_task(db, task_id)
    if db_task is None:
        return False
    db.delete(db_task)
    db.commit()
    return True


def task_to_out(task: models.Task) -> schemas.TaskOut:
    """Attach the joined project name that TaskOut expects."""
    return schemas.TaskOut(
        id=task.id,
        title=task.title,
        priority=task.priority,
        due_date=task.due_date,
        project_id=task.project_id,
        project_name=task.project.name if task.project else None,
    )


# ---------- Statistics (SQL aggregation — no manual Python counting) ----------

def get_overall_stats(db: Session) -> dict:
    row = db.query(
        func.count(models.Task.id).label("total"),
        func.sum(case((models.Task.priority == "high", 1), else_=0)).label("high"),
        func.sum(case((models.Task.priority == "medium", 1), else_=0)).label("medium"),
        func.sum(case((models.Task.priority == "low", 1), else_=0)).label("low"),
    ).one()
    return {
        "total_tasks": row.total or 0,
        "high_priority": row.high or 0,
        "medium_priority": row.medium or 0,
        "low_priority": row.low or 0,
    }


def get_project_stats(db: Session) -> list[dict]:
    rows = (
        db.query(
            models.Project.id.label("project_id"),
            models.Project.name.label("project_name"),
            func.count(models.Task.id).label("total"),
            func.sum(case((models.Task.priority == "high", 1), else_=0)).label("high"),
            func.sum(case((models.Task.priority == "medium", 1), else_=0)).label("medium"),
            func.sum(case((models.Task.priority == "low", 1), else_=0)).label("low"),
        )
        .outerjoin(models.Task, models.Task.project_id == models.Project.id)
        .group_by(models.Project.id, models.Project.name)
        .order_by(models.Project.id)
        .all()
    )
    return [
        {
            "project_id": r.project_id,
            "project_name": r.project_name,
            "total_tasks": r.total or 0,
            "high_priority": r.high or 0,
            "medium_priority": r.medium or 0,
            "low_priority": r.low or 0,
        }
        for r in rows
    ]
