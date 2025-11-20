import sys
import os

# Add the parent directory to the Python path to resolve the 'app' module
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

# Test for creating a patient
def test_create_patient():
    response = client.post(
        "/api/patients/",
        json={
            "org_id": 1,
            "patient_id": "P001",
            "name": "John Doe",
            "fname": "John",
            "lname": "Doe",
            "phone": "1234567890",
            "dob": "1990-01-01",
            "email": "john.doe@example.com",
            "caregiver_name": "Jane Doe",
            "caregiver_email": "jane.doe@example.com",
            "caregiver_phone": "0987654321"
        }
    )
    assert response.status_code == 200
    assert response.json()["name"] == "John Doe"

# Test for updating a patient
def test_update_patient():
    response = client.put(
        "/api/patients/1",
        json={
            "phone": "1234567891",
            "dob": "1991-01-01"
        }
    )
    assert response.status_code == 200
    assert response.json()["phone"] == "1234567891"

# Test for listing patients
def test_list_patients():
    response = client.get("/api/patients/?org_id=1")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

# Test for getting a patient
def test_get_patient():
    response = client.get("/api/patients/1")
    assert response.status_code == 200
    assert response.json()["id"] == 1

# Test for getting patient readings
def test_get_patient_readings():
    response = client.get("/api/patients/1/readings")
    assert response.status_code == 200
    assert isinstance(response.json(), list)