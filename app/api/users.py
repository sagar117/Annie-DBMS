# app/api/users.py
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import db_todo, models_user, schemas

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/users", tags=["users"])


def get_db():
    dbs = db_todo.SessionLocal()
    try:
        yield dbs
    finally:
        dbs.close()


@router.post("/", response_model=schemas.UserOut)
def create_or_get_user(user: schemas.UserCreate, db_session: Session = Depends(get_db)):
    """
    Create a new user or return existing user if google_id already exists.
    Used for Google SSO login.
    """
    # Check if user already exists by google_id
    existing_user = db_session.query(models_user.User).filter(
        models_user.User.google_id == user.google_id
    ).first()
    
    if existing_user:
        # Update user information
        for key, value in user.dict(exclude_unset=True).items():
            setattr(existing_user, key, value)
        db_session.commit()
        db_session.refresh(existing_user)
        return existing_user
    
    # Create new user
    db_user = models_user.User(**user.dict())
    db_session.add(db_user)
    db_session.commit()
    db_session.refresh(db_user)
    return db_user


@router.get("/{user_id}", response_model=schemas.UserOut)
def get_user(user_id: int, db_session: Session = Depends(get_db)):
    """
    Get user by ID.
    """
    user = db_session.query(models_user.User).filter(models_user.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/email/{email}", response_model=schemas.UserOut)
def get_user_by_email(email: str, db_session: Session = Depends(get_db)):
    """
    Get user by email.
    """
    user = db_session.query(models_user.User).filter(models_user.User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/google/{google_id}", response_model=schemas.UserOut)
def get_user_by_google_id(google_id: str, db_session: Session = Depends(get_db)):
    """
    Get user by Google ID.
    """
    user = db_session.query(models_user.User).filter(models_user.User.google_id == google_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user
