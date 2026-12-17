from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Optional, List, Dict, Any, Union, Literal
from datetime import datetime, date
from pydantic import field_validator

# User Schemas
class UserCreate(BaseModel):
    google_id: str
    email: str
    name: Optional[str] = None
    given_name: Optional[str] = None
    family_name: Optional[str] = None
    picture: Optional[str] = None
    locale: Optional[str] = None

class UserOut(BaseModel):
    id: int
    google_id: str
    email: str
    name: Optional[str]
    given_name: Optional[str]
    family_name: Optional[str]
    picture: Optional[str]
    locale: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class OrgCreate(BaseModel):
    name: str
    address: Optional[str] = None
    logo: Optional[str] = None
    password: Optional[str] = None
    email: Optional[EmailStr] = None

class OrgOut(BaseModel):
    id: int
    name: str
    address: Optional[str]
    logo: Optional[str]
    email: Optional[EmailStr] = None

    model_config = ConfigDict(from_attributes=True)

class SchedulerSettingUpdate(BaseModel):
    timezone: str = "UTC"
    days_of_week: List[int] = [1, 2, 3, 4, 5]
    local_time: str = "09:00"
    agent: str = "annie_RPM"
    patient_scope: str = "all"
    call_spacing_seconds: int = 30
    enabled: bool = True

    @field_validator("days_of_week")
    @classmethod
    def validate_days(cls, value: List[int]):
        if not value or any(day < 0 or day > 6 for day in value):
            raise ValueError("days_of_week must contain values from 0 (Sunday) to 6 (Saturday)")
        return sorted(set(value))

    @field_validator("local_time")
    @classmethod
    def validate_time(cls, value: str):
        datetime.strptime(value, "%H:%M")
        return value

    @field_validator("patient_scope")
    @classmethod
    def validate_scope(cls, value: str):
        if value not in {"all", "pending"}:
            raise ValueError("patient_scope must be all or pending")
        return value

    @field_validator("call_spacing_seconds")
    @classmethod
    def validate_spacing(cls, value: int):
        if value < 0 or value > 3600:
            raise ValueError("call_spacing_seconds must be between 0 and 3600")
        return value

class PatientCreate(BaseModel):
    org_id: int
    patient_id: str
    fname:Optional[str]
    lname: Optional[str]
    name: str
    phone: Optional[str] = None
    dob: Optional[datetime] = None
    email: str | None = None 
    caregiver_name: Optional[str] = None
    caregiver_email: Optional[EmailStr] = None
    caregiver_phone: Optional[str] = None
    imei_number: Optional[int] = None

class PatientUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    dob: Optional[datetime] = None
    imei_number: Optional[int] = None

class PatientOut(BaseModel):
    preferred_language: Optional[Literal["en", "hi", "hinglish"]] = None
    id: int
    org_id: int
    patient_id: str
    name: str
    fname: str
    lname: str
    phone: Optional[str]
    dob: Optional[datetime]
    email: str | None = None 
    caregiver_name: Optional[str] = None
    caregiver_email: Optional[EmailStr] = None
    caregiver_phone: Optional[str] = None
    imei_number: Optional[int] = None
    class Config:
        orm_mode = True

class CallCreate(BaseModel):
    org_id: int
    patient_id: Optional[int] = None
    script_agent: Optional[str] = None  # agent name (maps to prompts)
    metadata: Optional[dict] = {}

class CallOut(BaseModel):
    id: int
    org_id: int
    patient_id: Optional[int]
    status: str
    start_time: Optional[datetime]
    end_time: Optional[datetime]
    duration_seconds: Optional[int]
    transcript: Optional[str]
    summary: Optional[str]
    agent: Optional[str] 
    twilio_call_sid: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class ReadingOut(BaseModel):
    id: int
    patient_id: int
    call_id: Optional[int]
    reading_type: str
    value: str
    units: Optional[str]
    recorded_at: Optional[datetime]
    raw_text: Optional[str]

    model_config = ConfigDict(from_attributes=True)


class RoleCreate(BaseModel):
    org_id: int
    first_name: str
    last_name: Optional[str] = None
    role: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    password: Optional[str] = None
    address: Optional[str] = None


class RoleOut(BaseModel):
    id: int
    org_id: int
    first_name: str
    last_name: Optional[str]
    role: str
    email: Optional[EmailStr]
    phone: Optional[str]
    address: Optional[str]
    created_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)


# HMES Reading Schemas
class HMESReadingsData(BaseModel):
    steps: Optional[int] = None
    heart_rate: Optional[int] = None
    blood_oxygen: Optional[int] = None
    sleep: Optional[float] = None  # hours


class HMESReadingCreate(BaseModel):
    org_id: int
    patient_id: int
    readings_date: datetime
    readings: HMESReadingsData


class HMESReadingUpdate(BaseModel):
    readings_date: Optional[datetime] = None
    readings: Optional[HMESReadingsData] = None


class HMESReadingOut(BaseModel):
    id: int
    org_id: int
    patient_id: int
    readings_date: datetime
    readings: dict  # JSON data
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class HMESReadingBulkCreate(BaseModel):
    readings: List[HMESReadingCreate]


class PatientWithHMESReading(BaseModel):
    patient_id: int
    patient_name: str
    org_id: int
    readings_date: datetime
    readings: dict  # JSON data
    reading_id: int

    model_config = ConfigDict(from_attributes=True)


class EmergencyEventCreate(BaseModel):
    call_id: int | None = None
    patient_id: int
    severity: str
    signal_text: str | None = None
    detector_info: dict | None = None

class EmergencyEventOut(BaseModel):
    id: int
    call_id: int | None
    patient_id: int
    severity: str | None
    detected_at: datetime
    signal_text: str | None
    detector_info: dict | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ToDo Schemas
class TodoCreate(BaseModel):
    userid: int
    task_name: str
    task_details: Optional[str] = None
    task_type: Optional[str] = None
    priority: Optional[str] = None
    duedate: Optional[date] = None
    deadline: Optional[datetime] = None
    reminder: bool = False
    action: Optional[str] = None
    isBookable: bool = False
    bookingType: Optional[str] = None
    bookingDetails: Optional[Dict[str, Any]] = None


class TodoUpdate(BaseModel):
    task_name: Optional[str] = None
    task_details: Optional[str] = None
    task_type: Optional[str] = None
    priority: Optional[str] = None
    duedate: Optional[date] = None
    deadline: Optional[datetime] = None
    reminder: Optional[bool] = None
    action: Optional[str] = None
    isBookable: Optional[bool] = None
    bookingType: Optional[str] = None
    bookingDetails: Optional[Dict[str, Any]] = None


class TodoOut(BaseModel):
    id: int
    userid: int
    task_name: str
    task_details: Optional[str]
    task_type: Optional[str]
    priority: Optional[str]
    duedate: Optional[date]
    deadline: Optional[datetime]
    reminder: bool
    action: Optional[str]
    isBookable: bool
    bookingType: Optional[str]
    bookingDetails: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# HealthAssist Sync Schemas
class HealthAssistSyncRequest(BaseModel):
    patient_id: Optional[int] = None
    imei_number: Optional[int] = None
    # If both provided, patient_id takes precedence
    # At least one must be provided


class HealthAssistSyncResponse(BaseModel):
    status: str  # "success" | "up_to_date" | "partial" | "error"
    message: str
    patient_id: int
    patient_name: str
    imei_number: Optional[int]
    synced_dates: List[date]
    new_readings_count: int
    updated_readings_count: int
    skipped_readings_count: int
    readings: Optional[List[HMESReadingOut]] = None


# HealthAssist Org Sync Schemas
class HealthAssistOrgSyncRequest(BaseModel):
    org_id: int


class HealthAssistPatientSyncDetail(BaseModel):
    patient_id: int
    patient_name: str
    imei_number: Optional[int]
    status: str  # "success" | "error" | "no_data"
    message: str
    new_readings_count: int
    updated_readings_count: int
    skipped_readings_count: int
    synced_dates: List[date]


class HealthAssistOrgSyncResponse(BaseModel):
    org_id: int
    org_name: str
    total_patients_with_imei: int
    patients_synced_successfully: int
    patients_failed: int
    patients_no_data: int
    total_new_readings: int
    total_updated_readings: int
    patient_details: List[HealthAssistPatientSyncDetail]

