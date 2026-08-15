"""
Seed the database with a demo user, two projects, and a handful of tasks
covering all three priorities and a mix of due-date formats.

Safe to run repeatedly — it only inserts data the first time (checks for an
existing user before doing anything).

Usage:
    python seed.py
"""
from sqlalchemy.orm import Session

import models
from database import Base, SessionLocal, engine


def seed_if_empty(db: Session) -> None:
    if db.query(models.User).first() is not None:
        return

    user = models.User(name="Alex Morgan", email="alex@example.com")
    db.add(user)
    db.commit()
    db.refresh(user)

    project_names = ["Website Redesign", "Mobile App Launch"]
    projects = []
    for name in project_names:
        project = models.Project(name=name, owner_id=user.id)
        db.add(project)
        projects.append(project)
    db.commit()
    for project in projects:
        db.refresh(project)

    tasks = [
        dict(title="Design homepage mockup", priority="high",
             due_date="2026-08-20", project_id=projects[0].id),
        dict(title="Set up CI/CD pipeline", priority="medium",
             due_date="next friday", project_id=projects[0].id),
        dict(title="Write landing page copy", priority="low",
             due_date="whenever", project_id=projects[0].id),
        dict(title="Fix login screen validation bug", priority="high",
             due_date="tomorrow", project_id=projects[1].id),
        dict(title="Implement push notifications", priority="medium",
             due_date="next week", project_id=projects[1].id),
        dict(title="Prepare App Store screenshots", priority="low",
             due_date="2026-09-01", project_id=projects[1].id),
        dict(title="Draft social media schedule", priority="medium",
             due_date="today", project_id=projects[1].id),
    ]
    for task_data in tasks:
        db.add(models.Task(**task_data))
    db.commit()


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        before = db.query(models.User).count()
        if before > 0:
            print("Database already seeded — skipping (users table is non-empty).")
        else:
            seed_if_empty(db)
            print("Seed complete:")
            print(f"  users:    {db.query(models.User).count()}")
            print(f"  projects: {db.query(models.Project).count()}")
            print(f"  tasks:    {db.query(models.Task).count()}")
    finally:
        db.close()
