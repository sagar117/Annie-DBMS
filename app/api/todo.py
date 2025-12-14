# app/api/todo.py
import logging
from typing import List, Optional
from datetime import datetime, date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app import db_todo, models_todo, schemas

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/todo", tags=["todo"])


def get_db():
    dbs = db_todo.SessionLocal()
    try:
        yield dbs
    finally:
        dbs.close()


@router.post("/", response_model=schemas.TodoOut)
def create_todo(todo: schemas.TodoCreate, db_session: Session = Depends(get_db)):
    """
    Create a new todo task.
    """
    db_todo_item = models_todo.Todo(**todo.dict())
    db_session.add(db_todo_item)
    db_session.commit()
    db_session.refresh(db_todo_item)
    return db_todo_item


@router.get("/", response_model=List[schemas.TodoOut])
def list_todos(
    userid: Optional[int] = Query(None, description="Filter by user ID"),
    task_type: Optional[str] = Query(None, description="Filter by task type"),
    priority: Optional[str] = Query(None, description="Filter by priority"),
    reminder: Optional[bool] = Query(None, description="Filter by reminder"),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=500),
    db_session: Session = Depends(get_db),
):
    """
    List all todo tasks with optional filters.
    Filter by userid to get tasks for a specific user.
    """
    q = db_session.query(models_todo.Todo)
    
    if userid:
        q = q.filter(models_todo.Todo.userid == userid)
    if task_type:
        q = q.filter(models_todo.Todo.task_type == task_type)
    if priority:
        q = q.filter(models_todo.Todo.priority == priority)
    if reminder is not None:
        q = q.filter(models_todo.Todo.reminder == reminder)
    
    # Order by duedate (soonest first), then by priority
    q = q.order_by(models_todo.Todo.duedate.asc().nullslast(), models_todo.Todo.priority.desc())
    
    items = q.offset((page - 1) * limit).limit(limit).all()
    return items


@router.get("/{todo_id}", response_model=schemas.TodoOut)
def get_todo(todo_id: int, userid: Optional[int] = Query(None, description="Filter by user ID"), db_session: Session = Depends(get_db)):
    """
    Get a specific todo task by ID.
    Optionally filter by userid to ensure user owns the task.
    """
    q = db_session.query(models_todo.Todo).filter(models_todo.Todo.id == todo_id)
    
    if userid:
        q = q.filter(models_todo.Todo.userid == userid)
    
    todo = q.first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todo


@router.put("/{todo_id}", response_model=schemas.TodoOut)
def update_todo(
    todo_id: int,
    todo_update: schemas.TodoUpdate,
    userid: Optional[int] = Query(None, description="Filter by user ID for security"),
    db_session: Session = Depends(get_db)
):
    """
    Update a todo task.
    Optionally filter by userid to ensure user owns the task.
    """
    q = db_session.query(models_todo.Todo).filter(models_todo.Todo.id == todo_id)
    
    if userid:
        q = q.filter(models_todo.Todo.userid == userid)
    
    todo = q.first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    
    # Update fields
    for key, value in todo_update.dict(exclude_unset=True).items():
        setattr(todo, key, value)
    
    todo.updated_at = datetime.utcnow()
    db_session.commit()
    db_session.refresh(todo)
    return todo


@router.delete("/{todo_id}", response_model=dict)
def delete_todo(todo_id: int, userid: Optional[int] = Query(None, description="Filter by user ID for security"), db_session: Session = Depends(get_db)):
    """
    Delete a todo task.
    Optionally filter by userid to ensure user owns the task.
    """
    q = db_session.query(models_todo.Todo).filter(models_todo.Todo.id == todo_id)
    
    if userid:
        q = q.filter(models_todo.Todo.userid == userid)
    
    todo = q.first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    
    task_name = todo.task_name
    db_session.delete(todo)
    db_session.commit()
    
    return {
        "message": "Todo deleted successfully",
        "todo_id": todo_id,
        "task_name": task_name
    }
