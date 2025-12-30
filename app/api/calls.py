# app/api/calls.py
import logging
import html
import os
import requests
import json as _json
from urllib.parse import urlparse
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, date as _date

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

from app.services.sms import send_marketing_sms
from app.services.agent_config import AGENT_CONFIG

from app import db, models, schemas

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/calls", tags=["calls"])


# -------------------------------
# DB session dependency
# -------------------------------
def get_db():
    dbs = db.SessionLocal()
    try:
        yield dbs
    finally:
        dbs.close()


# -------------------------------
# Host normalization
# -------------------------------
def _normalize_host(h: str | None) -> str:
    if not h:
        return ""
    h = h.strip()
    if h.startswith("http://") or h.startswith("https://"):
        return urlparse(h).netloc
    return h


# -------------------------------
# Simple country detector from E.164 (+<cc>...)
# -------------------------------
_CC_MAP = {
    "91": "IN", "1": "US", "44": "GB", "61": "AU", "81": "JP", "49": "DE",
    "33": "FR", "39": "IT", "34": "ES", "971": "AE", "65": "SG", "852": "HK",
}
_CC_ORDER = sorted(_CC_MAP.keys(), key=len, reverse=True)


def _detect_country_e164(e164: str) -> Optional[str]:
    if not e164 or not e164.startswith("+"):
        return None
    digits = e164[1:]
    for cc in _CC_ORDER:
        if digits.startswith(cc):
            return _CC_MAP.get(cc)
    return None


# -------------------------------
# Telephony provider abstraction
# -------------------------------
class _TelephonyProvider:
    name: str
    def create_call(self, to_number: str, from_number: str, url: str, method: str = "GET") -> Tuple[bool, Optional[str], str]:
        raise NotImplementedError


class _TwilioProvider(_TelephonyProvider):
    name = "twilio"
    def __init__(self):
        self.sid = os.getenv("TWILIO_ACCOUNT_SID")
        self.token = os.getenv("TWILIO_AUTH_TOKEN")
        self.from_number = os.getenv("TWILIO_FROM_NUMBER") or os.getenv("TWILIO_FROM")

    def create_call(self, to_number: str, from_number: str, url: str, method: str = "GET") -> Tuple[bool, Optional[str], str]:
        if not (self.sid and self.token and (from_number or self.from_number)):
            return (False, None, "Twilio credentials or FROM missing")
        _from = from_number or self.from_number
        try:
            resp = requests.post(
                f"https://api.twilio.com/2010-04-01/Accounts/{self.sid}/Calls.json",
                auth=(self.sid, self.token),
                data={"To": to_number, "From": _from, "Url": url, "Method": method},
                timeout=20,
            )
            if resp.status_code in (200, 201):
                sid = resp.json().get("sid")
                return (True, sid, "")
            return (False, None, f"{resp.status_code} {resp.text}")
        except Exception as e:
            return (False, None, str(e))


class _SignalWireProvider(_TelephonyProvider):
    name = "signalwire"
    def __init__(self):
        self.project_id = os.getenv("SW_PROJECT_ID") or os.getenv("SIGNALWIRE_PROJECT_ID")
        self.api_token = os.getenv("SW_API_TOKEN") or os.getenv("SIGNALWIRE_API_TOKEN")
        self.space = os.getenv("SW_SPACE") or os.getenv("SIGNALWIRE_SPACE")
        self.from_number = os.getenv("SW_FROM_NUMBER") or os.getenv("SIGNALWIRE_FROM_NUMBER")
        if self.space and not self.space.endswith(".signalwire.com"):
            self.space = f"{self.space}.signalwire.com"

    def create_call(self, to_number: str, from_number: str, url: str, method: str = "GET") -> Tuple[bool, Optional[str], str]:
        if not (self.project_id and self.api_token and self.space and (from_number or self.from_number)):
            return (False, None, "SignalWire credentials/space or FROM missing")
        _from = from_number or self.from_number
        try:
            base = f"https://{self.space}/api/laml/2010-04-01/Accounts/{self.project_id}/Calls.json"
            resp = requests.post(
                base,
                auth=(self.project_id, self.api_token),
                data={"To": to_number, "From": _from, "Url": url, "Method": method},
                timeout=20,
            )
            if resp.status_code in (200, 201):
                sid = resp.json().get("sid") or resp.json().get("Sid")
                return (True, sid, "")
            return (False, None, f"{resp.status_code} {resp.text}")
        except Exception as e:
            return (False, None, str(e))


def _provider_by_name(name: str) -> _TelephonyProvider:
    n = (name or "").strip().lower()
    if n in ("signalwire", "sw", "signal_wire"):
        return _SignalWireProvider()
    return _TwilioProvider()


def _get_default_provider() -> _TelephonyProvider:
    return _provider_by_name((os.getenv("TELEPHONY_PROVIDER") or "twilio").strip().lower())


def _select_provider_for_number(to_number: str) -> _TelephonyProvider:
    """
    Country-based routing if enabled via env:
      - ENABLE_COUNTRY_ROUTING=1/true
      - ROUTE_PROVIDER_IN=twilio (default)
      - ROUTE_PROVIDER_DEFAULT=signalwire (default)
    """
    enabled = (os.getenv("ENABLE_COUNTRY_ROUTING") or "").lower() in ("1", "true", "yes")
    if not enabled:
        return _get_default_provider()
    iso = _detect_country_e164(to_number or "")
    if iso == "IN":
        return _provider_by_name(os.getenv("ROUTE_PROVIDER_IN", "twilio"))
    return _provider_by_name(os.getenv("ROUTE_PROVIDER_DEFAULT", "signalwire"))


# -------------------------------
# List calls (by org and date/range)
# -------------------------------
@router.get("/", response_model=List[schemas.CallOut])
def list_calls(
    org_id: int = Query(..., description="Organization ID"),
    date: Optional[_date] = Query(None, description="Filter by date (YYYY-MM-DD)"),
    from_date: Optional[datetime] = Query(None, description="Created at >= (ISO datetime)"),
    to_date: Optional[datetime] = Query(None, description="Created at <= (ISO datetime)"),
    db_session: Session = Depends(get_db),
):
    q = db_session.query(models.Call).filter(models.Call.org_id == org_id)
    if date:
        start = datetime.combine(date, datetime.min.time())
        end = datetime.combine(date, datetime.max.time())
        q = q.filter(models.Call.created_at >= start, models.Call.created_at <= end)
    if from_date:
        q = q.filter(models.Call.created_at >= from_date)
    if to_date:
        q = q.filter(models.Call.created_at <= to_date)
    return q.order_by(models.Call.created_at.desc()).all()


# -------------------------------
# Create outbound call (country routing + PUBLIC_HOST)
# -------------------------------
@router.post("/outbound")
def outbound_call(request: Request, payload: Dict[str, Any]):
    body = payload or {}
    org_id = body.get("org_id")
    patient_id = body.get("patient_id")
    to_number = body.get("to_number")
    agent = body.get("agent") or "annie_RPM"
    from_number_override = body.get("from_number")

    if not (org_id and patient_id and to_number):
        raise HTTPException(status_code=400, detail="org_id, patient_id and to_number are required")

    session = db.SessionLocal()
    try:
        new_call = models.Call(
            org_id=org_id,
            patient_id=patient_id,
            agent=agent,
            status="initiated",
            twilio_call_sid=None,
            start_time=None,
            end_time=None,
            transcript=None,
            summary=None,
        )
        session.add(new_call)
        session.commit()
        session.refresh(new_call)
        call_id = new_call.id

        public_host = _normalize_host(os.getenv("PUBLIC_HOST"))
        host = public_host if public_host else _normalize_host(request.url.netloc)
        twiml_url = f"https://{host}/api/calls/twiml/outbound/{call_id}?agent={html.escape(agent)}"

        provider = _select_provider_for_number(to_number)
        logger.info("[outbound] provider=%s to=%s url=%s", provider.name, to_number, twiml_url)

        ok, sid, err = provider.create_call(
            to_number=to_number,
            from_number=from_number_override or "",
            url=twiml_url,
            method="GET",
        )
        if ok and sid:
            new_call.twilio_call_sid = sid  # reuse column for either provider
            session.add(new_call)
            session.commit()
        else:
            logger.warning("[%s] create call failed: %s", provider.name, err)

        return {"call_id": call_id, "status": "initiated", "provider": provider.name}
    finally:
        session.close()


# -------------------------------
# Create outbound call WITHOUT org_id/patient_id requirements (simple/quick)
# -------------------------------
@router.post("/outbound-simple")
def outbound_call_simple(request: Request, payload: Dict[str, Any]):
    """
    Initiate an outbound call WITHOUT requiring org_id or patient_id.
    Creates a minimal Call record with NULL org_id/patient_id (like the working /outbound API).
    
    Request body:
    {
      "to_number": "+15551234567",  // required
      "agent": "annie_RPM",          // optional, defaults to annie_RPM
      "from_number": "+15559876543"  // optional, uses provider default
    }
    
    Uses the SAME WebSocket pattern as /outbound (with call_id in path).
    """
    body = payload or {}
    to_number = body.get("to_number")
    agent = body.get("agent") or "annie_RPM"
    from_number_override = body.get("from_number")

    if not to_number:
        raise HTTPException(status_code=400, detail="to_number is required")

    # Create Call record (same as /outbound, but with NULL org_id/patient_id)
    session = db.SessionLocal()
    try:
        new_call = models.Call(
            org_id=None,  # Allow NULL
            patient_id=None,  # Allow NULL
            agent=agent,
            status="initiated",
            twilio_call_sid=None,
            start_time=None,
            end_time=None,
            transcript=None,
            summary=None,
        )
        session.add(new_call)
        session.commit()
        session.refresh(new_call)
        call_id = new_call.id

        # Use the SAME TwiML URL pattern as /outbound (with call_id in path)
        public_host = _normalize_host(os.getenv("PUBLIC_HOST"))
        host = public_host if public_host else _normalize_host(request.url.netloc)
        twiml_url = f"https://{host}/api/calls/twiml/outbound/{call_id}?agent={html.escape(agent)}"

        # Select provider based on destination number
        provider = _select_provider_for_number(to_number)
        logger.info("[outbound-simple] provider=%s to=%s agent=%s url=%s", 
                    provider.name, to_number, agent, twiml_url)

        # Initiate the call via Twilio/SignalWire
        logger.info("[outbound-simple] Calling provider.create_call() - to=%s from=%s url=%s", 
                    to_number, from_number_override or "default", twiml_url)
        
        ok, sid, err = provider.create_call(
            to_number=to_number,
            from_number=from_number_override or "",
            url=twiml_url,
            method="GET",
        )
        
        logger.info("[outbound-simple] Provider response: ok=%s sid=%s err=%s", ok, sid, err)
        
        if ok and sid:
            new_call.twilio_call_sid = sid
            session.add(new_call)
            session.commit()
            logger.info("[outbound-simple] Call initiated successfully, call_id=%s sid=%s", call_id, sid)
            return {
                "call_id": call_id,
                "status": "initiated",
                "to_number": to_number,
                "agent": agent,
                "provider": provider.name,
                "twilio_call_sid": sid
            }
        else:
            logger.error("[outbound-simple] Call failed: %s", err)
            raise HTTPException(status_code=500, detail=f"Failed to initiate call: {err}")
    finally:
        session.close()


# -------------------------------
# Helper: Handle incoming call logic
# -------------------------------
async def _handle_incoming_call(request: Request, agent_override: Optional[str] = None) -> Response:
    """
    Shared logic for handling incoming calls from Twilio/SignalWire.
    Used by both /api/calls/incoming and legacy /twilio/{agent} endpoints.
    
    NO DATABASE INTERACTION - Just returns TwiML to connect to WebSocket.
    The WebSocket bridge will create the Call record when connection is established.
    """
    logger.info(f"[incoming] Request method: {request.method}, URL: {request.url}")
    logger.info(f"[incoming] Headers: {dict(request.headers)}")
    
    # Get form data from Twilio webhook - try multiple approaches
    data = {}
    
    if request.method == "POST":
        # Try to read form data
        try:
            form_data = await request.form()
            data = dict(form_data)
            logger.info(f"[incoming] POST request - form_data keys: {list(data.keys())}")
        except Exception as e:
            logger.error(f"[incoming] Failed to read form data: {e}")
            # Try reading raw body
            try:
                body = await request.body()
                logger.info(f"[incoming] Raw body: {body}")
            except Exception as e2:
                logger.error(f"[incoming] Failed to read body: {e2}")
    else:
        # GET request - check query params
        data = dict(request.query_params)
        logger.info(f"[incoming] GET request - query_params keys: {list(data.keys())}")
    
    logger.info(f"[incoming] Raw data received: {data}")
    
    caller_number = data.get("From") or data.get("from") or ""
    called_number = data.get("To") or data.get("to") or ""
    call_sid = data.get("CallSid") or data.get("call_sid") or ""
    
    logger.info(f"[incoming] Received call from {caller_number} to {called_number}, CallSid={call_sid}")
    
    # Use agent override from URL path if provided, otherwise default to annie_RPM
    agent = agent_override or "annie_RPM"
    
    # Generate WebSocket stream URL with call metadata in query params
    # The bridge will use these params to create the Call record
    public_host = _normalize_host(os.getenv("PUBLIC_HOST"))
    host = public_host if public_host else _normalize_host(request.url.netloc)
    
    # Build query params for WebSocket (URL-encoded)
    from urllib.parse import urlencode
    ws_params = {
        "agent": agent,
        "from": caller_number,
        "to": called_number,
        "call_sid": call_sid,
        "direction": "inbound"  # Flag to indicate this is an incoming call
    }
    ws_query = urlencode(ws_params)
    stream_url = f"wss://{host}/ws?{ws_query}"
    
    # Return TwiML to connect to WebSocket
    twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Connect>
    <Stream url="{stream_url.replace('"','&quot;')}"/>
  </Connect>
</Response>"""
    
    logger.info(f"[incoming] Returning TwiML with stream_url={stream_url}")
    return Response(content=twiml, media_type="application/xml")


# -------------------------------
# Incoming call webhook (Twilio/SignalWire) - Primary endpoint
# -------------------------------
@router.api_route("/incoming", methods=["GET", "POST"])
async def incoming_call(request: Request):
    """
    Webhook for incoming calls from Twilio/SignalWire.
    When someone calls your Twilio number, this endpoint is triggered.
    """
    return await _handle_incoming_call(request)


# -------------------------------
# TwiML/LaML for outbound
# -------------------------------
@router.api_route("/twiml/outbound/{call_id}", methods=["GET", "POST"])
async def twiml_outbound(call_id: int, request: Request, agent: Optional[str] = None):
    agent_name = request.query_params.get("agent") or agent or "annie_RPM"
    public_host = _normalize_host(os.getenv("PUBLIC_HOST"))
    host = public_host if public_host else _normalize_host(request.url.netloc)
    stream_url = f"wss://{host}/ws/{call_id}?agent={agent_name}"
    twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Connect>
    <Stream url="{stream_url.replace('"','&quot;')}"/>
  </Connect>
</Response>"""
    return Response(content=twiml, media_type="application/xml")


# -------------------------------
# TwiML for simple outbound calls (no call_id, uses query params)
# -------------------------------
@router.api_route("/twiml/simple", methods=["GET", "POST"])
async def twiml_simple(request: Request):
    """
    TwiML endpoint for simple outbound calls.
    Receives call metadata from query params and returns TwiML to connect to WebSocket.
    """
    # Get all query params
    agent = request.query_params.get("agent") or "annie_RPM"
    to_number = request.query_params.get("to") or ""
    from_number = request.query_params.get("from") or ""
    direction = request.query_params.get("direction") or "outbound"
    
    logger.info(f"[twiml/simple] agent={agent} to={to_number} from={from_number} direction={direction}")
    
    # Generate WebSocket URL with all metadata
    public_host = _normalize_host(os.getenv("PUBLIC_HOST"))
    host = public_host if public_host else _normalize_host(request.url.netloc)
    
    from urllib.parse import urlencode
    ws_params = {
        "agent": agent,
        "to": to_number,
        "from": from_number,
        "direction": direction
    }
    stream_url = f"wss://{host}/ws?{urlencode(ws_params)}"
    
    twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Connect>
    <Stream url="{stream_url.replace('"','&quot;')}"/>
  </Connect>
</Response>"""
    
    logger.info(f"[twiml/simple] Returning TwiML with stream_url={stream_url}")
    return Response(content=twiml, media_type="application/xml")


# -------------------------------
# Helper: persist single 'readings' row (delete old 'summary'/'readings')
# -------------------------------
def _persist_single_readings(session: Session, call: models.Call, parsed: Any):
    """
    Normalize `parsed` and persist exactly one row in readings table:
      - reading_type = 'readings'
      - value = JSON string: {"value": <to_store>}
    Deletes previous rows for this call with types 'summary' or 'readings' to keep single-row invariant.
    """
    try:
        # Determine what to store
        readings = []
        questionnaire = []
        
        # Extract readings and questionnaire from OpenAI response
        if not parsed:
            return  # Skip persistence for empty/None responses
            
        if not isinstance(parsed, dict):
            logger.error("Unexpected response format from OpenAI extraction: %s", type(parsed))
            return
            
        # Skip if we got an error response
        if "error" in parsed:
            logger.error("Skipping readings persistence due to extraction error: %s", parsed.get("error"))
            return
            
        # Handle readings array
        if "readings" in parsed and isinstance(parsed["readings"], list):
            for reading in parsed["readings"]:
                if isinstance(reading, dict):
                    if "BP" in reading:
                        # Keep BP readings as is - they'll be normalized later
                        readings.append(reading)
                    elif all(key in reading for key in ["type", "value", "units"]):
                        # Standard reading format: {"type": "pulse", "value": 80, "units": "bpm"}
                        readings.append(reading)
            
        # Handle single BP reading case
        elif "BP" in parsed and isinstance(parsed["BP"], dict):
            readings = [{"BP": parsed["BP"]}]
            
        # Extract questionnaire if present
        if "questionnaire" in parsed and isinstance(parsed["questionnaire"], list):
            for q in parsed["questionnaire"]:
                if isinstance(q, dict) and "question" in q:
                    questionnaire.append(q)

        # Validate and normalize BP readings
        normalized = []
        for reading in readings:
            if isinstance(reading, dict) and "BP" in reading:
                bp_data = reading["BP"]
                if isinstance(bp_data, dict):
                    # Ensure BP has systolic, diastolic and units
                    normalized_bp = {
                        "BP": {
                            "systolic": bp_data.get("systolic"),
                            "diastolic": bp_data.get("diastolic"),
                            "units": bp_data.get("units", "mmHg")
                        }
                    }
                    normalized.append(normalized_bp)
            elif reading:  # Keep non-empty readings
                normalized.append(reading)
                
        to_store = normalized if normalized else []

        # Delete any existing rows of type 'summary', 'readings', or 'questionnaire' for this call
        try:
            session.query(models.Reading).filter(models.Reading.call_id == call.id,
                                                 models.Reading.reading_type.in_(["summary", "readings", "questionnaire"])
                                                 ).delete(synchronize_session=False)
            session.commit()
        except Exception:
            session.rollback()

        # Store questionnaire if present
        questionnaire_added = False
        if questionnaire:
            questionnaire_reading = models.Reading(
                patient_id=call.patient_id,
                call_id=call.id,
                reading_type="questionnaire",
                value=_json.dumps({"value": questionnaire}),
                units=None,
                raw_text=str(questionnaire),
                recorded_at=datetime.utcnow()
            )
            session.add(questionnaire_reading)
            questionnaire_added = True

        # Persist 'readings' row only when there are actual readings OR when no questionnaire was provided.
        # This avoids creating an empty 'readings' row when only a questionnaire exists (which caused two rows for
        # the same call). The original behavior to always create an empty readings row is preserved when there is
        # no questionnaire data.
        row_value = to_store
        # ensure JSON-serializable: wrap scalars into {"value": scalar} earlier; lists/dicts kept as-is
        if not isinstance(row_value, (dict, list)):
            row_value = {"value": row_value}

        # Avoid double-wrapping if row_value already follows the {"value": ...} envelope
        if isinstance(row_value, dict) and "value" in row_value and len(row_value) == 1:
            stored_value = row_value
        else:
            stored_value = {"value": row_value}

        # If there are no readings to store but we already added a questionnaire, skip creating the empty
        # 'readings' row to avoid duplicating rows for the same call.
        if not to_store and questionnaire_added:
            try:
                session.commit()
            except Exception:
                session.rollback()
            return

        now = datetime.utcnow()
        rd = models.Reading(
            patient_id=call.patient_id,
            call_id=call.id,
            reading_type="readings",
            value=_json.dumps(stored_value),
            units=None,
            raw_text=str(row_value),
            recorded_at=call.end_time or call.start_time or now,
            created_at=now,
        )
        session.add(rd)
        session.commit()
    except Exception as e:
        try:
            session.rollback()
        except Exception:
            pass
        logger.exception("persist_single_readings failed: %s", e)


# -------------------------------
# Complete call (persist readings only)
# -------------------------------
@router.post("/{call_id}/complete")
def complete_call(call_id: int):
    session = db.SessionLocal()
    # visibility: log entry immediately so we can see the endpoint was invoked
    logger.info("[complete_call] invoked with call_id=%s", call_id)
    try:
        call = session.query(models.Call).filter(models.Call.id == call_id).first()
        if not call:
            logger.warning("[complete_call] call not found: %s", call_id)
            raise HTTPException(status_code=404, detail="Call not found")

        # Log call details for debugging SMS flow
        logger.info("[complete_call] call found id=%s agent=%s status=%s patient_id=%s twilio_call_sid=%s",
                    getattr(call, 'id', None), getattr(call, 'agent', None), getattr(call, 'status', None),
                    getattr(call, 'patient_id', None), getattr(call, 'twilio_call_sid', None))
        # Also print to stdout to help capture logs in environments where logging handlers are not showing
        try:
            print(f"[complete_call] call={call.id} agent={call.agent} status={call.status} patient_id={call.patient_id} twilio_call_sid={call.twilio_call_sid}")
        except Exception:
            pass

        if call.status != "completed":
            call.end_time = call.end_time or datetime.utcnow()
            call.status = "completed"
            if call.start_time and call.end_time:
                try:
                    call.duration_seconds = int((call.end_time - call.start_time).total_seconds())
                except Exception:
                    call.duration_seconds = None
            session.add(call)
            session.commit()

        transcript_text = (call.transcript or "") + "\n" + (call.summary or "")
        parsed = {}
        try:
            from app.services import openai_client
            parsed = openai_client.extract_readings_from_transcript(transcript_text) or {}
        except Exception as e:
            logger.exception("openai extraction failed: %s", e)

        # Save parsed summary into call.summary (optional) but DO NOT create 'summary' reading rows.
        try:
            if isinstance(parsed, dict) and parsed.get("summary"):
                call.summary = ((call.summary or "") + "\n[auto_summary] " + str(parsed["summary"]))[:8000]
                session.add(call)
                session.commit()
        except Exception as e:
            logger.exception("saving parsed summary failed: %s", e)

        # Persist parsed readings into a single readings row
        try:
            _persist_single_readings(session, call, parsed)
        except Exception as e:
            logger.exception("persisting single readings failed: %s", e)

        # Send SMS after call if enabled in agent config
        agent_config = AGENT_CONFIG.get(call.agent, AGENT_CONFIG.get("default", {}))
        send_sms_enabled = agent_config.get("send_sms_after_call", False)
        
        logger.info("[SMS] Checking agent '%s' - send_sms_after_call: %s", call.agent, send_sms_enabled)
        
        if send_sms_enabled and call.patient_id:
            try:
                patient = session.query(models.Patient).filter(models.Patient.id == call.patient_id).first()
                if patient and patient.phone:
                    logger.info("[SMS] Sending follow-up SMS to patient %s (agent: %s)", patient.id, call.agent)
                    ok, err = send_marketing_sms(patient.phone)
                    if not ok:
                        logger.error("[SMS] SMS failed for agent %s: %s", call.agent, err)
                else:
                    logger.warning("[SMS] Patient %s has no phone number (agent: %s)", call.patient_id, call.agent)
            except Exception as e:
                logger.exception("[SMS] Error in SMS flow: %s", e)

        return {"call_id": call.id, "status": "completed"}
    finally:
        session.close()


# -------------------------------
# Get call details
# -------------------------------
@router.get("/{call_id}")
def get_call(call_id: int):
    session = db.SessionLocal()
    try:
        call = session.query(models.Call).filter(models.Call.id == call_id).first()
        if not call:
            raise HTTPException(status_code=404, detail="Call not found")
        return {
            "id": call.id,
            "org_id": call.org_id,
            "patient_id": call.patient_id,
            "agent": getattr(call, "agent", None),
            "status": call.status,
            "start_time": call.start_time.isoformat() if call.start_time else None,
            "end_time": call.end_time.isoformat() if call.end_time else None,
            "duration_seconds": call.duration_seconds,
            "transcript": call.transcript,
            "summary": call.summary,
            "twilio_call_sid": call.twilio_call_sid,
            "created_at": call.created_at.isoformat() if getattr(call, "created_at", None) else None,
        }
    finally:
        session.close()


# -------------------------------
# Readings for a call (persist if missing = default)
# -------------------------------
@router.get("/{call_id}/readings")
def get_call_readings(call_id: int, persist_if_missing: bool = Query(True)):
    session = db.SessionLocal()
    try:
        rows = session.query(models.Reading).filter(models.Reading.call_id == call_id).all()
        if rows:
            # We only expect one readings row per call
            for r in rows:
                if r.reading_type == "readings":
                    try:
                        stored = _json.loads(r.value) if r.value else None
                        
                        # Extract the actual readings array - handle both new and old format
                        readings = []
                        if isinstance(stored, dict):
                            if "value" in stored and isinstance(stored["value"], list):
                                readings = stored["value"]  # New format
                            elif stored:
                                readings = [stored]  # Old format or single reading
                        elif isinstance(stored, list):
                            readings = stored
                            
                        # Return the readings array directly
                        return {
                            "call_id": call_id,
                            "from_db": True,
                            "readings": readings
                        }
                    except Exception as e:
                        logger.error("Failed to parse readings JSON: %s", e)
                        return {"call_id": call_id, "from_db": True, "readings": []}
                        
            # If no readings found but rows exist
            return {"call_id": call_id, "from_db": True, "readings": []}

        call = session.query(models.Call).filter(models.Call.id == call_id).first()
        if not call:
            raise HTTPException(status_code=404, detail="Call not found")

        from app.services import openai_client
        parsed = {}
        try:
            parsed = openai_client.extract_readings_from_transcript((call.transcript or "") + "\n" + (call.summary or "")) or {}
        except Exception as e:
            logger.exception("openai runtime extract failed: %s", e)
            if not persist_if_missing:
                return {"call_id": call_id, "from_db": False, "readings": []}

        if persist_if_missing:
            try:
                _persist_single_readings(session, call, parsed)
            except Exception as e:
                logger.exception("persist parsed readings (get_call_readings) failed: %s", e)

        # Ensure consistent empty array response if no readings
        readings = []
        if parsed and isinstance(parsed, dict) and "readings" in parsed:
            readings = parsed["readings"]
        elif parsed:
            readings = [parsed]

        return {"call_id": call_id, "from_db": False, "readings": readings}
    finally:
        session.close()


@router.get("/by-patient/{patient_id}")
def list_calls_by_patient(
    patient_id: int,
    date: Optional[_date] = Query(None, description="Filter by calendar date (YYYY-MM-DD)"),
    from_date: Optional[datetime] = Query(None, description="start_time >= (ISO datetime)"),
    to_date: Optional[datetime] = Query(None, description="end_time <= (ISO datetime)"),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=500),
    db_session: Session = Depends(get_db),
):
    """
    Return calls for a given patient (most recent first).
    Supports: ?date=YYYY-MM-DD OR ?from_date=&to_date=, plus pagination.
    Returns: {data: [], pagination: {page, limit, total, total_pages}}
    """
    q = db_session.query(models.Call).filter(models.Call.patient_id == patient_id)

    if date:
        start = datetime.combine(date, datetime.min.time())
        end = datetime.combine(date, datetime.max.time())
        q = q.filter(models.Call.start_time >= start, models.Call.start_time <= end)

    if from_date:
        q = q.filter(models.Call.start_time >= from_date)
    if to_date:
        q = q.filter(models.Call.end_time <= to_date)

    # Get total count
    total = q.count()
    
    # Get paginated results
    rows = (
        q.order_by(models.Call.start_time.desc().nullslast(), models.Call.created_at.desc().nullslast())
         .offset((page - 1) * limit)
         .limit(limit)
         .all()
    )
    
    # Calculate total pages
    total_pages = (total + limit - 1) // limit if total > 0 else 0
    
    return {
        "data": [schemas.CallOut.model_validate(row) for row in rows],
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": total_pages
        }
    }
