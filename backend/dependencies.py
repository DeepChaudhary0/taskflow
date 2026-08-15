"""Shared FastAPI dependencies."""
from database import SessionLocal


def get_db():
    """Yield a SQLAlchemy session and always close it. Reused by every route."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
