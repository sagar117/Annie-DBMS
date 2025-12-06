# app/api/reports.py
import logging
import json as _json
from typing import Optional
from datetime import datetime, date as _date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app import db, models, schemas

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/reports", tags=["reports"])


def get_db():
    dbs = db.SessionLocal()
    try:
        yield dbs
    finally:
        dbs.close()


@router.get("/questionnaire")
def get_questionnaire_report(
    org_id: int = Query(..., description="Organization ID (required)"),
    patient_id: Optional[int] = Query(None, description="Filter by specific patient (optional)"),
    from_date: Optional[_date] = Query(None, description="Start date (YYYY-MM-DD)"),
    to_date: Optional[_date] = Query(None, description="End date (YYYY-MM-DD)"),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=500),
    db_session: Session = Depends(get_db),
):
    """
    Get questionnaire report for an organization.
    Returns all questionnaire readings with parsed questions, responses, and ratings.
    
    - If patient_id is provided: returns data for that specific patient
    - If patient_id is NOT provided: returns data for ALL patients in the organization
    """
    
    # Base query: readings with type='questionnaire' joined with patients
    q = db_session.query(
        models.Reading.id.label("reading_id"),
        models.Reading.patient_id,
        models.Patient.name.label("patient_name"),
        models.Patient.org_id,
        models.Reading.call_id,
        models.Reading.value,
        models.Reading.recorded_at,
        func.date(models.Reading.recorded_at).label("date")
    ).join(
        models.Patient, models.Reading.patient_id == models.Patient.id
    ).filter(
        models.Reading.reading_type == "questionnaire",
        models.Patient.org_id == org_id
    )
    
    # Filter by patient_id if provided
    if patient_id is not None:
        q = q.filter(models.Reading.patient_id == patient_id)
    
    # Filter by date range if provided
    if from_date:
        q = q.filter(func.date(models.Reading.recorded_at) >= from_date)
    if to_date:
        q = q.filter(func.date(models.Reading.recorded_at) <= to_date)
    
    # Get total count
    total = q.count()
    
    # Get paginated results
    rows = (
        q.order_by(models.Reading.recorded_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    
    # Parse and format results
    data = []
    for row in rows:
        try:
            # Parse the JSON value field
            value_data = _json.loads(row.value)
            questionnaire = value_data.get("value", [])
            
            # Calculate summary statistics
            total_questions = len(questionnaire)
            ratings = [q.get("rating", 0) for q in questionnaire if q.get("rating")]
            avg_rating = sum(ratings) / len(ratings) if ratings else 0
            high_risk_count = sum(1 for r in ratings if r == 3)
            medium_risk_count = sum(1 for r in ratings if r == 2)
            low_risk_count = sum(1 for r in ratings if r == 1)
            
            data.append({
                "reading_id": row.reading_id,
                "patient_id": row.patient_id,
                "patient_name": row.patient_name,
                "org_id": row.org_id,
                "call_id": row.call_id,
                "date": row.date.isoformat() if row.date else None,
                "recorded_at": row.recorded_at.isoformat() if row.recorded_at else None,
                "questionnaire": questionnaire,
                "summary": {
                    "total_questions": total_questions,
                    "average_rating": round(avg_rating, 2),
                    "high_risk_count": high_risk_count,
                    "medium_risk_count": medium_risk_count,
                    "low_risk_count": low_risk_count
                }
            })
        except Exception as e:
            logger.error(f"Error parsing questionnaire reading {row.reading_id}: {e}")
            continue
    
    # Calculate total pages
    total_pages = (total + limit - 1) // limit if total > 0 else 0
    
    return {
        "data": data,
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": total_pages
        },
        "filters": {
            "org_id": org_id,
            "patient_id": patient_id,
            "from_date": from_date.isoformat() if from_date else None,
            "to_date": to_date.isoformat() if to_date else None
        }
    }
