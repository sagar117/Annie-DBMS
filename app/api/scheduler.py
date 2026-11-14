from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app import db, models, schemas
from app.services.scheduler import (
    get_schedule_status, schedule_id, stop_running_schedule,
    trigger_schedule, upsert_schedule,
)

router = APIRouter(prefix="/api/orgs", tags=["scheduler"])


def get_db():
    session = db.SessionLocal()
    try:
        yield session
    finally:
        session.close()


def serialize(row):
    return {
        "org_id": row.org_id,
        "timezone": row.timezone,
        "days_of_week": [int(day) for day in row.days_of_week.split(",")],
        "local_time": row.local_time,
        "agent": row.agent,
        "patient_scope": row.patient_scope,
        "call_spacing_seconds": row.call_spacing_seconds,
        "enabled": bool(row.enabled),
        "temporal_schedule_id": row.temporal_schedule_id,
    }


@router.get("/{org_id}/scheduler")
def get_scheduler(org_id: int, session: Session = Depends(get_db)):
    org = session.query(models.Organization).filter(models.Organization.id == org_id).first()
    if not org:
        raise HTTPException(404, "Organization not found")
    row = session.query(models.SchedulerSetting).filter(models.SchedulerSetting.org_id == org_id).first()
    return serialize(row) if row else {
        "org_id": org_id, "timezone": "UTC", "days_of_week": [1, 2, 3, 4, 5],
        "local_time": "09:00", "agent": "annie_RPM", "patient_scope": "all",
        "call_spacing_seconds": 30, "enabled": False, "temporal_schedule_id": None,
    }


@router.put("/{org_id}/scheduler")
async def save_scheduler(org_id: int, payload: schemas.SchedulerSettingUpdate,
                         session: Session = Depends(get_db)):
    if not session.query(models.Organization).filter(models.Organization.id == org_id).first():
        raise HTTPException(404, "Organization not found")
    try:
        ZoneInfo(payload.timezone)
    except ZoneInfoNotFoundError:
        raise HTTPException(422, "Invalid IANA timezone")

    row = session.query(models.SchedulerSetting).filter(models.SchedulerSetting.org_id == org_id).first()
    if not row:
        row = models.SchedulerSetting(org_id=org_id)
        session.add(row)
    for key, value in payload.model_dump().items():
        setattr(row, key, ",".join(map(str, value)) if key == "days_of_week" else value)
    row.temporal_schedule_id = schedule_id(org_id)
    session.commit()
    session.refresh(row)
    try:
        await upsert_schedule(row)
    except Exception as exc:
        raise HTTPException(503, f"Settings saved, but Temporal sync failed: {exc}")
    return serialize(row)


@router.post("/{org_id}/scheduler/run-now")
async def run_scheduler_now(org_id: int, session: Session = Depends(get_db)):
    row = session.query(models.SchedulerSetting).filter(models.SchedulerSetting.org_id == org_id).first()
    if not row:
        raise HTTPException(404, "Save scheduler settings before running")
    try:
        await trigger_schedule(org_id)
    except Exception as exc:
        raise HTTPException(503, f"Unable to trigger schedule: {exc}")
    return {"status": "triggered", "schedule_id": schedule_id(org_id)}


@router.get("/{org_id}/scheduler/status")
async def scheduler_status(org_id: int, session: Session = Depends(get_db)):
    row = session.query(models.SchedulerSetting).filter(models.SchedulerSetting.org_id == org_id).first()
    if not row:
        return {"running": False, "runs": [], "next_run_at": None}
    try:
        return await get_schedule_status(org_id)
    except Exception as exc:
        raise HTTPException(503, f"Unable to read scheduler status: {exc}")


@router.post("/{org_id}/scheduler/stop")
async def stop_scheduler(org_id: int, session: Session = Depends(get_db)):
    if not session.query(models.SchedulerSetting).filter(models.SchedulerSetting.org_id == org_id).first():
        raise HTTPException(404, "Scheduler settings not found")
    try:
        stopped = await stop_running_schedule(org_id)
    except Exception as exc:
        raise HTTPException(503, f"Unable to stop scheduler run: {exc}")
    return {"status": "stopped", "stopped_runs": stopped}
