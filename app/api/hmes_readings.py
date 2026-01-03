from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, date as _date, timedelta
import json as _json
import logging
from sqlalchemy.sql.functions import func
import requests
import os

from app import db, models, schemas

router = APIRouter(prefix="/api/hmes_readings", tags=["hmes_readings"])
logger = logging.getLogger(__name__)

# HealthAssist API Configuration
HEALTHASSIST_API_URL = os.getenv(
    "HEALTHASSIST_API_URL",
    "https://healthassist.wellcaretoday.com/integrations/getHealthData.php"
)
HEALTHASSIST_API_KEY = os.getenv("HEALTHASSIST_API_KEY")
HEALTHASSIST_API_USERNAME = os.getenv("HEALTHASSIST_API_USERNAME")
HEALTHASSIST_API_PASSWORD = os.getenv("HEALTHASSIST_API_PASSWORD")


def get_db():
    session = db.SessionLocal()
    try:
        yield session
    finally:
        session.close()


# -------------------------------
# Create single HMES reading
# -------------------------------
@router.post("/", response_model=schemas.HMESReadingOut)
def create_hmes_reading(reading: schemas.HMESReadingCreate, db_session: Session = Depends(get_db)):
    """
    Create a single HMES reading for a patient.
    """
    # Verify org exists
    org = db_session.query(models.Organization).filter(models.Organization.id == reading.org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail=f"Organization {reading.org_id} not found")
    
    # Verify patient exists
    patient = db_session.query(models.Patient).filter(models.Patient.id == reading.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail=f"Patient {reading.patient_id} not found")
    
    # Convert readings to JSON string
    readings_json = _json.dumps(reading.readings.dict())
    
    hmes_reading = models.HMESReading(
        org_id=reading.org_id,
        patient_id=reading.patient_id,
        readings_date=reading.readings_date,
        readings=readings_json
    )
    
    db_session.add(hmes_reading)
    db_session.commit()
    db_session.refresh(hmes_reading)
    
    # Parse readings back to dict for response
    hmes_reading.readings = _json.loads(hmes_reading.readings)
    
    return hmes_reading


# -------------------------------
# Bulk upload HMES readings
# -------------------------------
@router.post("/bulk", response_model=dict)
def bulk_create_hmes_readings(bulk_data: schemas.HMESReadingBulkCreate, db_session: Session = Depends(get_db)):
    """
    Bulk upload multiple HMES readings.
    Returns count of successful and failed inserts.
    """
    success_count = 0
    failed_count = 0
    errors = []
    
    for idx, reading in enumerate(bulk_data.readings):
        try:
            # Verify org exists
            org = db_session.query(models.Organization).filter(models.Organization.id == reading.org_id).first()
            if not org:
                failed_count += 1
                errors.append(f"Row {idx}: Organization {reading.org_id} not found")
                continue
            
            # Verify patient exists
            patient = db_session.query(models.Patient).filter(models.Patient.id == reading.patient_id).first()
            if not patient:
                failed_count += 1
                errors.append(f"Row {idx}: Patient {reading.patient_id} not found")
                continue
            
            # Convert readings to JSON string
            readings_json = _json.dumps(reading.readings.dict())
            
            hmes_reading = models.HMESReading(
                org_id=reading.org_id,
                patient_id=reading.patient_id,
                readings_date=reading.readings_date,
                readings=readings_json
            )
            
            db_session.add(hmes_reading)
            success_count += 1
            
        except Exception as e:
            failed_count += 1
            errors.append(f"Row {idx}: {str(e)}")
            logger.error(f"Failed to insert HMES reading at index {idx}: {e}")
    
    try:
        db_session.commit()
    except Exception as e:
        db_session.rollback()
        raise HTTPException(status_code=500, detail=f"Bulk insert failed: {str(e)}")
    
    return {
        "success_count": success_count,
        "failed_count": failed_count,
        "errors": errors if errors else None
    }


# -------------------------------
# Get all patients with HMES readings for a specific date
# (placed before /{reading_id} and uses two segments to avoid any collision)
# Added two aliases for flexibility.
# -------------------------------
@router.get("/patients/by-date", response_model=List[schemas.PatientWithHMESReading])
@router.get("/by-date/patients", response_model=List[schemas.PatientWithHMESReading])
def list_patients_with_hmes_readings_by_date(
    date: Optional[_date] = Query(None, description="Filter by specific date (YYYY-MM-DD), defaults to today"),
    org_id: Optional[int] = Query(None, description="Filter by organization ID"),
    db_session: Session = Depends(get_db)
):
    """
    Get all patients who have HMES readings for a specific date (defaults to today).
    Returns patient info with their HMES readings for that date.
    """
    # Default to today if no date provided
    target_date = date if date else _date.today()
    
    # Build query with join to get patient info
    q = db_session.query(
        models.HMESReading.id.label('reading_id'),
        models.HMESReading.patient_id,
        models.HMESReading.org_id,
        models.HMESReading.readings_date,
        models.HMESReading.readings,
        models.Patient.name.label('patient_name')
    ).join(
        models.Patient,
        models.HMESReading.patient_id == models.Patient.id
    ).filter(
        func.date(models.HMESReading.readings_date) == target_date  # Use func.date for date comparison
    )
    
    # Apply org filter if provided
    if org_id:
        q = q.filter(models.HMESReading.org_id == org_id)
    
    # Order by patient name
    rows = q.order_by(models.Patient.name).all()
    
    # Transform results
    results = []
    for row in rows:
        readings_data = _json.loads(row.readings) if isinstance(row.readings, str) else row.readings
        results.append({
            "reading_id": row.reading_id,
            "patient_id": row.patient_id,
            "patient_name": row.patient_name,
            "org_id": row.org_id,
            "readings_date": row.readings_date,
            "readings": readings_data
        })
    
    return results


# -------------------------------
# Debug: list routes for this router (helps verify deployment)
# -------------------------------
@router.get("/_routes", response_model=List[str])
def list_router_routes():
    try:
        paths = []
        for r in router.routes:
            try:
                p = getattr(r, "path", None) or getattr(r, "path_format", None)
                if p:
                    paths.append(p)
            except Exception:
                continue
        return sorted(paths)
    except Exception:
        return []


# -------------------------------
# Get HMES reading by ID
# -------------------------------
# @router.get("/{reading_id}", response_model=schemas.HMESReadingOut)
# def get_hmes_reading(reading_id: int, db_session: Session = Depends(get_db)):
#     """
#     Get a single HMES reading by ID.
#     """
#     reading = db_session.query(models.HMESReading).filter(models.HMESReading.id == reading_id).first()
#     if not reading:
#         raise HTTPException(status_code=404, detail="HMES reading not found")
    
#     # Parse readings JSON
#     reading.readings = _json.loads(reading.readings)
    
#     return reading


# -------------------------------
# List HMES readings by patient
# -------------------------------
@router.get("/patient/{patient_id}", response_model=List[schemas.HMESReadingOut])
def list_hmes_readings_by_patient(
    patient_id: int,
    date: Optional[_date] = Query(None, description="Filter by specific date (YYYY-MM-DD)"),
    from_date: Optional[datetime] = Query(None, description="readings_date >= (ISO datetime)"),
    to_date: Optional[datetime] = Query(None, description="readings_date <= (ISO datetime)"),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=500),
    db_session: Session = Depends(get_db)
):
    """
    Get HMES readings for a patient with optional date filtering and pagination.
    """
    # Verify patient exists
    patient = db_session.query(models.Patient).filter(models.Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")
    
    q = db_session.query(models.HMESReading).filter(models.HMESReading.patient_id == patient_id)
    
    # Apply date filters
    if date:
        start = datetime.combine(date, datetime.min.time())
        end = datetime.combine(date, datetime.max.time())
        q = q.filter(models.HMESReading.readings_date >= start, models.HMESReading.readings_date <= end)
    
    if from_date:
        q = q.filter(models.HMESReading.readings_date >= from_date)
    if to_date:
        q = q.filter(models.HMESReading.readings_date <= to_date)
    
    # Order by most recent first
    rows = (
        q.order_by(models.HMESReading.readings_date.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    
    # Parse readings JSON for each row
    for row in rows:
        row.readings = _json.loads(row.readings)
    
    return rows


# -------------------------------
# Update HMES reading
# -------------------------------
@router.put("/{reading_id}", response_model=schemas.HMESReadingOut)
def update_hmes_reading(
    reading_id: int,
    reading_update: schemas.HMESReadingUpdate,
    db_session: Session = Depends(get_db)
):
    """
    Update an existing HMES reading.
    """
    reading = db_session.query(models.HMESReading).filter(models.HMESReading.id == reading_id).first()
    if not reading:
        raise HTTPException(status_code=404, detail="HMES reading not found")
    
    # Update fields if provided
    if reading_update.readings_date is not None:
        reading.readings_date = reading_update.readings_date
    
    if reading_update.readings is not None:
        reading.readings = _json.dumps(reading_update.readings.dict())
    
    reading.updated_at = datetime.utcnow()
    
    db_session.add(reading)
    db_session.commit()
    db_session.refresh(reading)
    
    # Parse readings back to dict for response
    reading.readings = _json.loads(reading.readings)
    
    return reading


# -------------------------------
# Delete HMES reading
# -------------------------------
@router.delete("/{reading_id}")
def delete_hmes_reading(reading_id: int, db_session: Session = Depends(get_db)):
    """
    Delete an HMES reading by ID.
    """
    reading = db_session.query(models.HMESReading).filter(models.HMESReading.id == reading_id).first()
    if not reading:
        raise HTTPException(status_code=404, detail="HMES reading not found")
    
    db_session.delete(reading)
    db_session.commit()
    
    return {"message": "HMES reading deleted successfully", "id": reading_id}


# -------------------------------
# Sync HealthAssist Data
# -------------------------------
@router.post("/sync-healthassist", response_model=schemas.HealthAssistSyncResponse)
def sync_healthassist_data(
    request: schemas.HealthAssistSyncRequest,
    db_session: Session = Depends(get_db)
):
    """
    Sync health data from HealthAssist server for a patient.
    Fetches data from 1 month ago to today.
    
    - If patient has IMEI number, fetches data from HealthAssist API
    - Compares with existing readings in database
    - Creates new readings or updates existing ones
    - Returns sync status and statistics
    """
    
    # Validate input: at least one identifier must be provided
    if not request.patient_id and not request.imei_number:
        raise HTTPException(
            status_code=400,
            detail="Either patient_id or imei_number must be provided"
        )
    
    # Find patient
    patient = None
    if request.patient_id:
        patient = db_session.query(models.Patient).filter(
            models.Patient.id == request.patient_id
        ).first()
    elif request.imei_number:
        patient = db_session.query(models.Patient).filter(
            models.Patient.imei_number == request.imei_number
        ).first()
    
    if not patient:
        raise HTTPException(
            status_code=404,
            detail=f"Patient not found with provided {'patient_id' if request.patient_id else 'imei_number'}"
        )
    
    # Check if patient has IMEI number
    if not patient.imei_number:
        raise HTTPException(
            status_code=400,
            detail=f"Patient {patient.name} (ID: {patient.id}) does not have an IMEI number configured"
        )
    
    # Calculate date range: 1 month ago to today
    end_date = _date.today()
    start_date = end_date - timedelta(days=30)
    
    # Prepare request parameters
    params = {
        "start_date": start_date.strftime("%Y-%m-%d"),
        "end_date": end_date.strftime("%Y-%m-%d"),
        "imei": str(patient.imei_number)
    }
    
    # Prepare authentication headers
    headers = {}
    auth = None
    
    # Add API key if configured (try multiple common header formats)
    if HEALTHASSIST_API_KEY:
        # Try common API key header formats
        headers["Authorization"] = f"Bearer {HEALTHASSIST_API_KEY}"
        headers["X-API-Key"] = HEALTHASSIST_API_KEY
        # Some APIs also accept API key as query param
        params["api_key"] = HEALTHASSIST_API_KEY
        logger.info("Using API Key authentication")
    
    # Add Basic Auth if configured
    if HEALTHASSIST_API_USERNAME and HEALTHASSIST_API_PASSWORD:
        auth = (HEALTHASSIST_API_USERNAME, HEALTHASSIST_API_PASSWORD)
        logger.info("Using Basic authentication")
    
    # Warning if no authentication configured
    if not HEALTHASSIST_API_KEY and not (HEALTHASSIST_API_USERNAME and HEALTHASSIST_API_PASSWORD):
        logger.warning(
            "⚠️  No HealthAssist API authentication configured! "
            "Set HEALTHASSIST_API_KEY or HEALTHASSIST_API_USERNAME/PASSWORD environment variables. "
            "You will likely get 401 Unauthorized errors."
        )
    
    # Call HealthAssist API
    try:
        logger.info(f"Calling HealthAssist API for IMEI {patient.imei_number}")
        response = requests.get(
            HEALTHASSIST_API_URL,
            params=params,
            headers=headers if headers else None,
            auth=auth,
            timeout=30  # 30 second timeout
        )
        
        # Log the actual URL being called (without sensitive data)
        logger.info(f"HealthAssist API URL: {response.url.split('?')[0]}")
        
        response.raise_for_status()
        healthassist_data = response.json()
        
        # Log the response structure for debugging
        logger.info(f"HealthAssist API response type: {type(healthassist_data)}")
        if isinstance(healthassist_data, dict):
            logger.info(f"HealthAssist API response keys: {list(healthassist_data.keys())}")
        
    except requests.exceptions.HTTPError as e:
        # Specific handling for 401 Unauthorized
        if e.response.status_code == 401:
            logger.error(f"HealthAssist API authentication failed (401 Unauthorized)")
            raise HTTPException(
                status_code=502,
                detail=(
                    "HealthAssist API authentication failed. "
                    "Please configure HEALTHASSIST_API_KEY or "
                    "HEALTHASSIST_API_USERNAME/PASSWORD environment variables. "
                    "Contact HealthAssist support for API credentials."
                )
            )
        else:
            logger.error(f"HealthAssist API HTTP error: {e}")
            raise HTTPException(
                status_code=502,
                detail=f"HealthAssist API error: {e.response.status_code} - {e.response.reason}"
            )
        
    except requests.exceptions.Timeout:
        raise HTTPException(
            status_code=504,
            detail="HealthAssist API request timed out"
        )
    except requests.exceptions.RequestException as e:
        logger.error(f"HealthAssist API error: {e}")
        raise HTTPException(
            status_code=502,
            detail=f"Failed to fetch data from HealthAssist API: {str(e)}"
        )
    except ValueError as e:
        logger.error(f"Invalid JSON response from HealthAssist: {e}")
        raise HTTPException(
            status_code=502,
            detail="Invalid response format from HealthAssist API"
        )
    
    # Process the response
    # HealthAssist returns: {'start_date': '...', 'end_date': '...', 'users': [...]}
    # Each user has 'vitals' object with arrays: steps, heartrate, spo2, temperature
    
    if not isinstance(healthassist_data, dict) or 'users' not in healthassist_data:
        logger.warning(f"Unexpected HealthAssist response format. Keys: {list(healthassist_data.keys()) if isinstance(healthassist_data, dict) else 'not a dict'}")
        return schemas.HealthAssistSyncResponse(
            status="error",
            message="Invalid response format from HealthAssist",
            patient_id=patient.id,
            patient_name=patient.name,
            imei_number=patient.imei_number,
            synced_dates=[],
            new_readings_count=0,
            updated_readings_count=0,
            skipped_readings_count=0,
            readings=[]
        )
    
    users = healthassist_data.get('users', [])
    if not users:
        logger.info("No users found in HealthAssist response")
        return schemas.HealthAssistSyncResponse(
            status="up_to_date",
            message="No user data available from HealthAssist",
            patient_id=patient.id,
            patient_name=patient.name,
            imei_number=patient.imei_number,
            synced_dates=[],
            new_readings_count=0,
            updated_readings_count=0,
            skipped_readings_count=0,
            readings=[]
        )
    
    # Process the first user (or find matching user by IMEI)
    user_data = users[0]
    logger.info(f"Processing user: {user_data.get('user_id')}, IMEI: {user_data.get('imei')}")
    
    # Extract vitals object
    vitals = user_data.get('vitals', {})
    if not vitals:
        logger.info("No vitals data found for user")
        return schemas.HealthAssistSyncResponse(
            status="up_to_date",
            message="No vitals data available from HealthAssist",
            patient_id=patient.id,
            patient_name=patient.name,
            imei_number=patient.imei_number,
            synced_dates=[],
            new_readings_count=0,
            updated_readings_count=0,
            skipped_readings_count=0,
            readings=[]
        )
    
    # Track statistics
    new_count = 0
    updated_count = 0
    skipped_count = 0
    synced_dates = []
    synced_readings = []
    
    # Organize readings by date - combine all vitals from same date
    readings_by_date = {}
    
    # Process steps
    for step_entry in vitals.get('steps', []):
        try:
            datetime_str = step_entry.get('datetime', '')
            reading_date = datetime.strptime(datetime_str[:10], "%Y-%m-%d").date()
            
            if reading_date not in readings_by_date:
                readings_by_date[reading_date] = {
                    'steps': [],
                    'heart_rate': [],
                    'spo2': [],
                    'temperature': []
                }
            
            readings_by_date[reading_date]['steps'].append({
                'datetime': datetime_str,
                'value': step_entry.get('steps')
            })
        except Exception as e:
            logger.warning(f"Error processing step entry: {e}")
            continue
    
    # Process heart rate
    for hr_entry in vitals.get('heartrate', []):
        try:
            datetime_str = hr_entry.get('datetime', '')
            reading_date = datetime.strptime(datetime_str[:10], "%Y-%m-%d").date()
            
            if reading_date not in readings_by_date:
                readings_by_date[reading_date] = {
                    'steps': [],
                    'heart_rate': [],
                    'spo2': [],
                    'temperature': []
                }
            
            readings_by_date[reading_date]['heart_rate'].append({
                'datetime': datetime_str,
                'value': hr_entry.get('heart_rate')
            })
        except Exception as e:
            logger.warning(f"Error processing heart rate entry: {e}")
            continue
    
    # Process SpO2
    for spo2_entry in vitals.get('spo2', []):
        try:
            datetime_str = spo2_entry.get('datetime', '')
            reading_date = datetime.strptime(datetime_str[:10], "%Y-%m-%d").date()
            
            if reading_date not in readings_by_date:
                readings_by_date[reading_date] = {
                    'steps': [],
                    'heart_rate': [],
                    'spo2': [],
                    'temperature': []
                }
            
            readings_by_date[reading_date]['spo2'].append({
                'datetime': datetime_str,
                'value': spo2_entry.get('spo2') or spo2_entry.get('blood_oxygen')
            })
        except Exception as e:
            logger.warning(f"Error processing SpO2 entry: {e}")
            continue
    
    # Process temperature
    for temp_entry in vitals.get('temperature', []):
        try:
            datetime_str = temp_entry.get('datetime', '')
            reading_date = datetime.strptime(datetime_str[:10], "%Y-%m-%d").date()
            
            if reading_date not in readings_by_date:
                readings_by_date[reading_date] = {
                    'steps': [],
                    'heart_rate': [],
                    'spo2': [],
                    'temperature': []
                }
            
            readings_by_date[reading_date]['temperature'].append({
                'datetime': datetime_str,
                'value': temp_entry.get('temperature')
            })
        except Exception as e:
            logger.warning(f"Error processing temperature entry: {e}")
            continue
    
    logger.info(f"Organized readings into {len(readings_by_date)} dates")
    
    # Now save readings grouped by date
    for reading_date, vitals_data in readings_by_date.items():
        try:
            # Aggregate vitals data for this date
            # Steps: Sum all steps for the day
            total_steps = None
            if vitals_data.get('steps'):
                total_steps = sum(entry['value'] for entry in vitals_data['steps'] if entry['value'] is not None)
            
            # Heart Rate: Calculate average
            avg_heart_rate = None
            if vitals_data.get('heart_rate'):
                hr_values = [entry['value'] for entry in vitals_data['heart_rate'] if entry['value'] is not None]
                if hr_values:
                    avg_heart_rate = int(sum(hr_values) / len(hr_values))
            
            # SpO2: Calculate average
            avg_spo2 = None
            if vitals_data.get('spo2'):
                spo2_values = [entry['value'] for entry in vitals_data['spo2'] if entry['value'] is not None]
                if spo2_values:
                    avg_spo2 = int(sum(spo2_values) / len(spo2_values))
            
            # Temperature: Calculate average
            avg_temperature = None
            if vitals_data.get('temperature'):
                temp_values = [entry['value'] for entry in vitals_data['temperature'] if entry['value'] is not None]
                if temp_values:
                    avg_temperature = round(sum(temp_values) / len(temp_values), 1)
            
            # Create structured readings data with aggregated values
            readings_data = schemas.HMESReadingsData(
                steps=total_steps,
                heart_rate=vitals_data.get('heart_rate'),
                blood_oxygen=vitals_data.get('spo2'),
            # Create structured readings data with aggregated values
            readings_data = schemas.HMESReadingsData(
                steps=total_steps,
                heart_rate=avg_heart_rate,
                blood_oxygen=avg_spo2,
                sleep=None,  # Not provided in current HealthAssist response
                temperature=avg_temperature
            )
            
            # Check if reading already exists for this patient and date
            existing_reading = db_session.query(models.HMESReading).filter(
                models.HMESReading.patient_id == patient.id,
                func.date(models.HMESReading.readings_date) == reading_date
            ).first()
            
            readings_json = _json.dumps(readings_data.dict())
            
            if existing_reading:
                # Compare data
                existing_data = _json.loads(existing_reading.readings)
                new_data = readings_data.dict()
                
                if existing_data == new_data:
                    # Data is identical, skip
                    skipped_count += 1
                    continue
                else:
                    # Update existing reading
                    existing_reading.readings = readings_json
                    existing_reading.updated_at = datetime.utcnow()
                    db_session.add(existing_reading)
                    updated_count += 1
                    synced_dates.append(reading_date)
                    
                    # Prepare for response (create a copy with dict readings)
                    response_reading = type('obj', (object,), {
                        'id': existing_reading.id,
                        'org_id': existing_reading.org_id,
                        'patient_id': existing_reading.patient_id,
                        'readings_date': existing_reading.readings_date,
                        'readings': new_data,
                        'created_at': existing_reading.created_at,
                        'updated_at': datetime.utcnow()
                    })()
                    synced_readings.append(response_reading)
            else:
                # Create new reading
                new_reading = models.HMESReading(
                    org_id=patient.org_id,
                    patient_id=patient.id,
                    readings_date=datetime.combine(reading_date, datetime.min.time()),
                    readings=readings_json
                )
                db_session.add(new_reading)
                new_count += 1
                synced_dates.append(reading_date)
                
                # Prepare for response (need to flush to get ID, then create response copy)
                db_session.flush()
                response_reading = type('obj', (object,), {
                    'id': new_reading.id,
                    'org_id': new_reading.org_id,
                    'patient_id': new_reading.patient_id,
                    'readings_date': new_reading.readings_date,
                    'readings': readings_data.dict(),
                    'created_at': new_reading.created_at,
                    'updated_at': new_reading.updated_at
                })()
                synced_readings.append(response_reading)
                
        except Exception as e:
            logger.error(f"Error processing HealthAssist reading for date {reading_date}: {e}")
            skipped_count += 1
            continue
    
    # Commit all changes
    try:
        db_session.commit()
    except Exception as e:
        db_session.rollback()
        logger.error(f"Database commit failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save readings to database: {str(e)}"
        )
    
    # Determine status
    if new_count == 0 and updated_count == 0:
        status = "up_to_date"
        message = "All readings are already in sync"
    elif skipped_count > 0 and (new_count > 0 or updated_count > 0):
        status = "partial"
        message = f"Synced {new_count + updated_count} readings, skipped {skipped_count}"
    else:
        status = "success"
        message = f"Successfully synced {new_count + updated_count} readings"
    
    return schemas.HealthAssistSyncResponse(
        status=status,
        message=message,
        patient_id=patient.id,
        patient_name=patient.name,
        imei_number=patient.imei_number,
        synced_dates=sorted(set(synced_dates)),
        new_readings_count=new_count,
        updated_readings_count=updated_count,
        skipped_readings_count=skipped_count,
        readings=None  # Don't return readings in response to keep it lightweight
    )

