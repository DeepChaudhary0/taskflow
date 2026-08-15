"""Database engine, session factory, and declarative base."""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Anchor the SQLite file to this file's own directory (backend/) so it lands
# in the same place regardless of the process's current working directory.
_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "taskflow.db")
SQLALCHEMY_DATABASE_URL = f"sqlite:///{_DB_PATH}"

# check_same_thread=False is required for SQLite when used with FastAPI's
# threaded request handling.
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()
