# app/db_todo.py
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os

# Separate database for ToDo
TODO_DATABASE_URL = os.getenv("TODO_DATABASE_URL", "sqlite:///./todo.db")

# Use check_same_thread=False for SQLite + multithreading in uvicorn
engine = create_engine(
    TODO_DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in TODO_DATABASE_URL else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def init_db():
    """Initialize the database and create tables"""
    Base.metadata.create_all(bind=engine)
