from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from app.models import Patient
from datetime import datetime

# Replace with your database URL
DATABASE_URL = "sqlite:///annie.db"  # Update this if using a different database

def update_patient_dob():
    """
    Update the `dob` field in the `patients` table to store only the date part.
    """
    engine = create_engine(DATABASE_URL)
    session = Session(bind=engine)

    try:
        # Fetch all patients
        patients = session.query(Patient).all()

        for patient in patients:
            if patient.dob:
                # Ensure only the date part is saved
                if isinstance(patient.dob, datetime):
                    patient.dob = patient.dob.date()

        # Commit the changes
        session.commit()
        print("Updated all patient DOBs to store only the date part.")

    except Exception as e:
        print(f"An error occurred: {e}")
        session.rollback()

    finally:
        session.close()

if __name__ == "__main__":
    update_patient_dob()