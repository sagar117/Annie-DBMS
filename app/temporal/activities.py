import html
import os
from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo
from temporalio import activity
from app import db, models
from app.api.calls import _normalize_host, _select_provider_for_number
from app.temporal.workflows import OrganizationCallInput


@activity.defn(name="load_eligible_patients")
def load_eligible_patients(data: OrganizationCallInput) -> list[int]:
    session = db.SessionLocal()
    try:
        patients = session.query(models.Patient).filter(
            models.Patient.org_id == data.org_id,
            models.Patient.phone.isnot(None),
        ).all()
        if data.patient_scope == "all":
            return [patient.id for patient in patients if patient.phone]

        local_now = datetime.now(ZoneInfo(data.timezone))
        local_start = datetime.combine(local_now.date(), time.min, ZoneInfo(data.timezone))
        local_end = datetime.combine(local_now.date(), time.max, ZoneInfo(data.timezone))
        start_utc = local_start.astimezone(timezone.utc).replace(tzinfo=None)
        end_utc = local_end.astimezone(timezone.utc).replace(tzinfo=None)
        completed = {
            row[0] for row in session.query(models.Call.patient_id).filter(
                models.Call.org_id == data.org_id,
                models.Call.status == "completed",
                models.Call.created_at >= start_utc,
                models.Call.created_at <= end_utc,
            ).all()
        }
        return [patient.id for patient in patients if patient.phone and patient.id not in completed]
    finally:
        session.close()


@activity.defn(name="initiate_scheduled_call")
def initiate_scheduled_call(payload: dict) -> dict:
    session = db.SessionLocal()
    try:
        patient = session.query(models.Patient).filter(
            models.Patient.id == payload["patient_id"],
            models.Patient.org_id == payload["org_id"],
        ).first()
        if not patient or not patient.phone:
            return {"success": False, "error": "Patient or phone not found"}

        call = models.Call(org_id=payload["org_id"], patient_id=patient.id,
                           agent=payload["agent"], status="initiated")
        session.add(call)
        session.commit()
        session.refresh(call)

        host = _normalize_host(os.getenv("PUBLIC_HOST"))
        if not host:
            call.status = "failed"
            session.commit()
            return {"success": False, "error": "PUBLIC_HOST is not configured"}
        url = f"https://{host}/api/calls/twiml/outbound/{call.id}?agent={html.escape(payload['agent'])}"
        provider = _select_provider_for_number(patient.phone)
        ok, sid, error = provider.create_call(patient.phone, "", url, "GET")
        if ok:
            call.twilio_call_sid = sid
        else:
            call.status = "failed"
        session.commit()
        return {"success": ok, "call_id": call.id, "provider": provider.name, "error": error}
    finally:
        session.close()
