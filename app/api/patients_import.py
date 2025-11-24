# app/api/patients_import.py

import random
import datetime
import pandas as pd
import os
import logging
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from app import db, models

logging.basicConfig(level=logging.DEBUG)

router = APIRouter(prefix="/api/patients", tags=["patients-import"])

def get_db():
    dbs = db.SessionLocal()
    try:
        yield dbs
    finally:
        dbs.close()


def generate_patient_id(org_id: int) -> str:
    """Generate patient ID = <org_id><YYMMDD><4-digit random>"""
    today = datetime.datetime.utcnow().strftime("%y%m%d")
    rand = str(random.randint(1000, 9999))
    return f"{org_id}{today}{rand}"


@router.post("/import")
async def import_patients(
    org_id: int = Query(..., description="Organization ID"),
    file: UploadFile = File(...),
    dry_run: bool = Query(False, description="If true, validate but don't insert"),
    db_session: Session = Depends(get_db),
):
    """
    Import patients from Excel sheet.
    Required headers: First Name, Last Name, phone, dob, email
    Optional headers: Caregiver Name, Caregiver Email, Caregiver Phone
    """
    try:
        # Determine the file extension
        file_extension = os.path.splitext(file.filename)[-1].lower()
        if file_extension == ".xlsx":
            df = pd.read_excel(file.file, engine="openpyxl")
        elif file_extension == ".xls":
            df = pd.read_excel(file.file, engine="xlrd")
        elif file_extension == ".csv":
            df = pd.read_csv(file.file)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format. Please upload a .xlsx, .xls, or .csv file.")
        
        # Log the file content for debugging
        logging.debug(f"File content: {df.head()}")
        logging.debug(f"File columns: {df.columns}")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read file: {e}")

    required_headers = ["First Name", "Last Name", "phone", "dob", "email"]
    for col in required_headers:
        if col not in df.columns:
            raise HTTPException(status_code=400, detail=f"Missing required column: {col}")

    # Optional caregiver headers
    optional_headers = ["Caregiver Name", "Caregiver Email", "Caregiver Phone"]
    
    inserted, skipped = 0, 0
    inserted_patients = []
    skipped_patients = []
    
    # Get existing phone numbers for this organization to check for duplicates
    existing_phones = set()
    existing_patients = db_session.query(models.Patient.phone).filter(
        models.Patient.org_id == org_id,
        models.Patient.phone.isnot(None)
    ).all()
    existing_phones = {phone[0] for phone in existing_patients if phone[0]}
    logging.debug(f"Found {len(existing_phones)} existing phone numbers in org {org_id}")

    for idx, row in df.iterrows():
        try:
            fname = str(row["First Name"]).strip() if pd.notna(row["First Name"]) else None
            lname = str(row["Last Name"]).strip() if pd.notna(row["Last Name"]) else None
            phone = str(row["phone"]).strip() if pd.notna(row["phone"]) else None
            dob_val = None
            if pd.notna(row["dob"]):
                if isinstance(row["dob"], (datetime.date, datetime.datetime)):
                    dob_val = row["dob"]
                else:
                    dob_val = datetime.datetime.strptime(str(row["dob"]), "%Y-%m-%d").date()
            email = str(row["email"]).strip() if pd.notna(row["email"]) else None

            # Extract caregiver details if columns exist
            caregiver_name = None
            caregiver_email = None
            caregiver_phone = None
            
            if "Caregiver Name" in df.columns and pd.notna(row.get("Caregiver Name")):
                caregiver_name = str(row["Caregiver Name"]).strip()
            
            if "Caregiver Email" in df.columns and pd.notna(row.get("Caregiver Email")):
                caregiver_email = str(row["Caregiver Email"]).strip()
            
            if "Caregiver Phone" in df.columns and pd.notna(row.get("Caregiver Phone")):
                caregiver_phone = str(row["Caregiver Phone"]).strip()

            # Ensure full_name is created if name is null
            full_name = f"{fname} {lname}".strip() if fname and lname else None

            if not fname or not lname or not phone or not full_name:
                skipped_patients.append({
                    "name": full_name or f"{fname or ''} {lname or ''}".strip(),
                    "phone": phone,
                    "dob": str(dob_val) if dob_val else None,
                    "reason": "Missing required fields (first name, last name, or phone)"
                })
                skipped += 1
                continue

            # Skip if phone number already exists in the same organization
            if phone in existing_phones:
                logging.info(f"Skipping row {idx + 2}: Phone {phone} already exists in org {org_id}")
                skipped_patients.append({
                    "name": full_name,
                    "phone": phone,
                    "dob": str(dob_val) if dob_val else None,
                    "reason": "Phone number already exists in this organization"
                })
                skipped += 1
                continue

            # Add phone to the set to track within this import batch
            existing_phones.add(phone)

            gen_pid = generate_patient_id(org_id)
            patient = models.Patient(
                org_id=org_id,
                patient_id=gen_pid,
                fname=fname,
                lname=lname,
                name=full_name,  # Ensure the name field is set
                phone=phone,
                dob=dob_val,
                email=email,
                caregiver_name=caregiver_name,
                caregiver_email=caregiver_email,
                caregiver_phone=caregiver_phone,
            )

            if not dry_run:
                db_session.add(patient)
                db_session.commit()
                db_session.refresh(patient)
            
            inserted_patients.append({
                "name": full_name,
                "phone": phone,
                "dob": str(dob_val) if dob_val else None,
                "patient_id": gen_pid
            })
            inserted += 1
        except Exception as e:
            skipped_patients.append({
                "name": f"{fname or ''} {lname or ''}".strip() if fname or lname else "Unknown",
                "phone": phone if phone else "Unknown",
                "dob": str(dob_val) if dob_val else None,
                "reason": f"Error: {str(e)}"
            })
            skipped += 1

    return {
        "org_id": org_id,
        "total_rows": len(df),
        "inserted_count": inserted,
        "skipped_count": skipped,
        "inserted_patients": inserted_patients,
        "skipped_patients": skipped_patients,
        "dry_run": dry_run,
    }
