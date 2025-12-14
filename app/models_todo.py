# app/models_todo.py
from sqlalchemy import Column, Integer, String, Text, Date, DateTime, Boolean, JSON, ForeignKey
from datetime import datetime
from app.db_todo import Base

class Todo(Base):
    __tablename__ = "todo"

    id = Column(Integer, primary_key=True, index=True)
    userid = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    task_name = Column(String, nullable=False)
    task_details = Column(Text, nullable=True)
    task_type = Column(String, nullable=True)
    priority = Column(String, nullable=True)
    duedate = Column(Date, nullable=True)
    deadline = Column(DateTime, nullable=True)
    reminder = Column(Boolean, default=False)
    action = Column(String, nullable=True)
    isBookable = Column(Boolean, default=False)
    bookingType = Column(String, nullable=True)
    bookingDetails = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
