# app/services/deepgram_handler.py
"""
Deepgram <-> Twilio bridge with DB-first agent resolution + personalized greeting.

Primary resolution order:
1) Parse call_id from path (handles /ws/NN, /ws/call_id=NN, and percent-encoded forms)
2) Fetch agent from DB using call_id (PRIMARY source of truth)
3) Fallback only to querystring agent if DB did not provide an agent

Then it requests mu-law@8000 from Deepgram and forwards audio both ways (no PCM conversion).
It logs at every decision point to help debug agent resolution issues.

NEW:
- If PERSONALIZED_GREETING is enabled (default), when call_id resolves to a patient,
  Annie greets them by first name and the patient/org context is prepended to the prompt.
"""

import asyncio
import base64
import json
import os
import requests
from app.services.sms import send_marketing_sms
from urllib.parse import urlparse, parse_qs, unquote
from datetime import datetime
from typing import Optional

import websockets
from websockets.exceptions import InvalidHandshake, ConnectionClosed
from sqlalchemy.sql import text
from app.services.agent_config import AGENT_CONFIG

# Env toggle (1/true enabled; 0/false disabled)
PERSONALIZED_GREETING = os.getenv("PERSONALIZED_GREETING", "1").lower() not in ("0", "false", "no")

# Project paths
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PROMPTS_DIR = os.path.join(BASE_DIR, "prompts")
DEFAULT_PROMPT_FILE = os.path.join(PROMPTS_DIR, "annie_RPM.txt")

DEEPGRAM_WS = "wss://agent.deepgram.com/v1/agent/converse"


# ==================== Weather & Horoscope API Helpers ====================

def get_weather_data(location: str) -> dict:
    """
    Fetch current weather data from WeatherAPI.com (free tier: 1M calls/month).
    Returns weather information or error message.
    """
    try:
        # Using WeatherAPI.com free tier (no key needed for basic usage, or add WEATHER_API_KEY to .env)
        api_key = os.getenv("WEATHER_API_KEY", "")  # Optional: add your key for more calls
        
        if api_key:
            url = f"http://api.weatherapi.com/v1/current.json?key={api_key}&q={location}&aqi=no"
        else:
            # Fallback to free service (wttr.in) - no API key needed
            url = f"https://wttr.in/{location}?format=j1"
        
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        data = response.json()
        
        if api_key:
            # WeatherAPI.com format
            return {
                "success": True,
                "location": data.get("location", {}).get("name", location),
                "temperature_f": data.get("current", {}).get("temp_f", "N/A"),
                "temperature_c": data.get("current", {}).get("temp_c", "N/A"),
                "condition": data.get("current", {}).get("condition", {}).get("text", "N/A"),
                "humidity": data.get("current", {}).get("humidity", "N/A"),
                "wind_mph": data.get("current", {}).get("wind_mph", "N/A"),
                "feels_like_f": data.get("current", {}).get("feelslike_f", "N/A")
            }
        else:
            # wttr.in format
            current = data.get("current_condition", [{}])[0]
            return {
                "success": True,
                "location": location,
                "temperature_f": current.get("temp_F", "N/A"),
                "temperature_c": current.get("temp_C", "N/A"),
                "condition": current.get("weatherDesc", [{}])[0].get("value", "N/A"),
                "humidity": current.get("humidity", "N/A"),
                "wind_mph": current.get("windspeedMiles", "N/A"),
                "feels_like_f": current.get("FeelsLikeF", "N/A")
            }
    except Exception as e:
        print(f"[get_weather_data] Error fetching weather for {location}: {e}")
        return {
            "success": False,
            "error": f"Unable to fetch weather data for {location}. Please try again."
        }


def get_horoscope_data(sign: str) -> dict:
    """
    Fetch daily horoscope from Aztro API (completely free, no key needed).
    Returns horoscope information or error message.
    """
    try:
        sign = sign.lower().strip()
        valid_signs = ["aries", "taurus", "gemini", "cancer", "leo", "virgo", 
                      "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces"]
        
        if sign not in valid_signs:
            return {
                "success": False,
                "error": f"Invalid zodiac sign: {sign}. Please use one of: {', '.join(valid_signs)}"
            }
        
        # Aztro API - POST request for today's horoscope
        url = f"https://aztro.sameerkumar.website/?sign={sign}&day=today"
        response = requests.post(url, timeout=5)
        response.raise_for_status()
        data = response.json()
        
        return {
            "success": True,
            "sign": sign.capitalize(),
            "date": data.get("current_date", "today"),
            "description": data.get("description", "No horoscope available"),
            "compatibility": data.get("compatibility", "N/A"),
            "mood": data.get("mood", "N/A"),
            "lucky_number": data.get("lucky_number", "N/A"),
            "lucky_time": data.get("lucky_time", "N/A"),
            "color": data.get("color", "N/A")
        }
    except Exception as e:
        print(f"[get_horoscope_data] Error fetching horoscope for {sign}: {e}")
        return {
            "success": False,
            "error": f"Unable to fetch horoscope for {sign}. Please try again."
        }

# ==================== End of API Helpers ====================


def prompt_file_for_agent(agent_name: Optional[str]) -> str:
    if not agent_name:
        return DEFAULT_PROMPT_FILE
    safe = "".join(ch for ch in agent_name if (ch.isalnum() or ch in ("-", "_")))
    candidate = os.path.join(PROMPTS_DIR, f"{safe}.txt")
    if os.path.isfile(candidate):
        return candidate
    return DEFAULT_PROMPT_FILE


def load_prompt(file_path: str) -> str:
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception as e:
        
        print("[load_prompt] failed to load prompt:", e)
        return ""


def _first_name(full_name: Optional[str]) -> Optional[str]:
    if not full_name:
        return None
    parts = [p for p in full_name.strip().split() if p]
    return parts[0] if parts else None


def sts_connect():
    api_key = os.getenv("DEEPGRAM_API_KEY")
    if not api_key:
        raise RuntimeError("DEEPGRAM_API_KEY environment variable is not set")
    return websockets.connect(DEEPGRAM_WS, subprotocols=["token", api_key])


def get_agent_config(agent: str):
    return AGENT_CONFIG.get(agent, AGENT_CONFIG["default"])


async def bridge_ws(ws, path_arg: str = None):
    """
    ws: FastAPI WebSocket (has send_text, receive)
    path_arg: raw path + query (e.g. b'/ws/call_id%3D70' on some setups, or '/ws/70?agent=...')
    """
    print(f"[bridge_ws] ==================== START ====================")
    print(f"[bridge_ws] Received WebSocket connection")
    print(f"[bridge_ws] raw path_arg={path_arg!r}")
    print(f"[bridge_ws] WebSocket object type: {type(ws)}")
    print(f"[bridge_ws] ===============================================")

    call_id = None
    agent = None
    parsed = None
    qs = {}

    # --- Robust parsing for call_id (handles percent-encoding) ---
    try:
        parsed = urlparse(path_arg or "")
        raw_path = parsed.path or ""
        raw_path_decoded = unquote(raw_path)
        print(f"[bridge_ws] raw_path={raw_path!r} decoded_path={raw_path_decoded!r}")

        # parse querystring if present
        try:
            qs = parse_qs(parsed.query)
        except Exception:
            qs = {}
        print(f"[bridge_ws] parsed.query = {qs}")

        # 1) Try querystring call_id
        vals = qs.get("call_id") or qs.get("CallId") or qs.get("call")
        if vals:
            try:
                call_id = int(vals[0])
                print(f"[bridge_ws] call_id parsed from querystring = {call_id}")
            except Exception as e:
                print(f"[bridge_ws] failed parsing call_id from querystring: {vals[0]} -> {e}")

        # 2) If not found, try path segment patterns
        if not call_id:
            parts = raw_path_decoded.strip("/").split("/")
            print(f"[bridge_ws] path parts (decoded) = {parts}")
            if len(parts) >= 2 and parts[0] == "ws":
                candidate = parts[1]
                # pattern: call_id=NN
                if "=" in candidate:
                    k, v = candidate.split("=", 1)
                    if k.lower() in ("call_id", "call", "id") and v.isdigit():
                        try:
                            call_id = int(v)
                            print(f"[bridge_ws] call_id parsed from path segment 'key=value' = {call_id}")
                        except Exception as e:
                            print(f"[bridge_ws] failed parsing numeric v from key=value: {e}")
                else:
                    # numeric segment
                    if candidate.isdigit():
                        try:
                            call_id = int(candidate)
                            print(f"[bridge_ws] call_id parsed from numeric path segment = {call_id}")
                        except Exception as e:
                            print(f"[bridge_ws] failed parsing numeric candidate: {e}")
    except Exception as e:
        print(f"[bridge_ws] error parsing path_arg for call_id: {e}")

    # --- Primary: DB-first agent lookup if call_id available ---
    patient = None
    org = None
    patient_id = None  # Track patient_id for function calls
    if call_id is not None:
        try:
            from app import db, models  # lazy import
            
            session = db.SessionLocal()
            try:
                call_row = session.query(models.Call).filter(models.Call.id == call_id).first()
                if call_row:
                    print(f"[bridge_ws] DB lookup: found call row id={call_id} agent={getattr(call_row, 'agent', None)}")
                    agent = getattr(call_row, "agent", None)
                    patient_id = getattr(call_row, "patient_id", None)  # Capture patient_id
                    # Log the retrieved patient_id
                    print(f"[bridge_ws] Retrieved patient_id: {patient_id}")
                    # Fetch patient + org for personalization
                    try:
                        if patient_id:
                            patient = session.query(models.Patient).filter(models.Patient.id == patient_id).first()
                        org = session.query(models.Organization).filter(models.Organization.id == call_row.org_id).first()
                    except Exception as e:
                        print(f"[bridge_ws] patient/org lookup failed: {e}")
                else:
                    print(f"[bridge_ws] DB lookup: NO call row found for id={call_id}")
            finally:
                session.close()
        except Exception as e:
            print(f"[bridge_ws] DB lookup exception for call_id={call_id}: {e}")
            agent = None
    else:
        print("[bridge_ws] call_id is None; cannot fetch agent from DB as primary source")

    # --- Fallback: check querystring for agent (only if DB didn't produce an agent) ---
    if agent is None:
        try:
            agent_vals = qs.get("agent") or qs.get("Agent") or qs.get("agent_name")
            if agent_vals:
                agent = agent_vals[0]
                print(f"[bridge_ws] agent found in querystring fallback = {agent}")
        except Exception:
            pass

    # --- Create Call record if call_id is None (incoming/outbound-simple flows) ---
    if call_id is None:
        try:
            direction_vals = qs.get("direction") or []
            direction = direction_vals[0] if direction_vals else "unknown"
            
            print(f"[bridge_ws] No call_id provided, direction={direction}. Creating Call record from query params...")
            
            from app import db, models
            session = db.SessionLocal()
            try:
                # Extract call metadata from query params
                from_number = (qs.get("from") or qs.get("From") or [""])[0]
                to_number = (qs.get("to") or qs.get("To") or [""])[0]
                call_sid = (qs.get("call_sid") or qs.get("CallSid") or [None])[0]
                
                # Try to find patient by phone number
                patient_lookup = None
                org_id_to_use = None
                
                if direction == "inbound" and from_number:
                    # Incoming call - look up patient by caller number
                    patient_lookup = session.query(models.Patient).filter(
                        models.Patient.phone == from_number
                    ).first()
                elif direction == "outbound" and to_number:
                    # Outbound call - look up patient by destination number
                    patient_lookup = session.query(models.Patient).filter(
                        models.Patient.phone == to_number
                    ).first()
                
                if patient_lookup:
                    patient = patient_lookup
                    patient_id = patient.id
                    org_id_to_use = patient.org_id
                    print(f"[bridge_ws] Found patient: {patient.name} (ID: {patient.id}, Org: {org_id_to_use})")
                else:
                    # No patient found - try to get default org
                    default_org = session.query(models.Organization).first()
                    if default_org:
                        org_id_to_use = default_org.id
                        print(f"[bridge_ws] No patient found, using default org_id={org_id_to_use}")
                    else:
                        # Create a default org if none exists
                        print(f"[bridge_ws] No org found, creating default Organization")
                        new_org = models.Organization(name="Default Organization", email=None, address=None)
                        session.add(new_org)
                        session.commit()
                        session.refresh(new_org)
                        org_id_to_use = new_org.id
                        print(f"[bridge_ws] Created default org with id={org_id_to_use}")
                
                # Create Call record
                new_call = models.Call(
                    org_id=org_id_to_use,
                    patient_id=patient_id,
                    agent=agent or "annie_RPM",
                    status="initiated",
                    twilio_call_sid=call_sid,
                    start_time=None,
                    end_time=None,
                    transcript=None,
                    summary=None,
                )
                session.add(new_call)
                session.commit()
                session.refresh(new_call)
                call_id = new_call.id
                
                print(f"[bridge_ws] Created Call record with id={call_id} for {direction} call")
                
                # Fetch org for personalization
                if org_id_to_use:
                    org = session.query(models.Organization).filter(
                        models.Organization.id == org_id_to_use
                    ).first()
                
            finally:
                session.close()
        except Exception as e:
            print(f"[bridge_ws] Error creating Call record from query params: {e}")
            import traceback
            traceback.print_exc()

    print(f"[bridge_ws] FINAL RESOLVE -> call_id={call_id} agent={agent}")

    # pick prompt file
    prompt_path = prompt_file_for_agent(agent)
    base_prompt = load_prompt(prompt_path)
    print(f"[bridge_ws] using prompt file: {prompt_path} (exists={os.path.isfile(prompt_path)})")

    # --- Personalized greeting + dynamic context block ---
    agent_config = get_agent_config(agent)

    # Use personalized greeting from agent config
    personalized_greeting = agent_config.get("personalized_greeting", True)

    greeting_text = "Hello"
    dynamic_prefix = ""
    if agent == "loantap_emi":
        greeting_text = "Hello, this is Annie, an automated assistant calling on behalf of Loan Tap."
        if patient and patient.name:
            dynamic_prefix = f"Intended recipient: {patient.name}. Use only to confirm the recipient.\n\n"
    elif personalized_greeting and patient:
        fname = _first_name(getattr(patient, "name", None)) or getattr(patient, "name", None)
        if fname:
            greeting_text = f"Hello {fname}"
        dob_iso = None
        try:
            if getattr(patient, "dob", None):
                dob_iso = patient.dob.strftime("%Y-%m-%d")
        except Exception:
            dob_iso = None
        org_name = getattr(org, "name", None)
        dyn_lines = [
            "### PATIENT CONTEXT (do not reveal confidential details):",
            f"- patient_legal_name: {getattr(patient, 'name', None) or 'unknown'}",
            f"- patient_first_name: {fname or 'unknown'}",
            f"- patient_id_internal: {getattr(patient, 'patient_id', None) or getattr(patient, 'id', None)}",
            f"- patient_dob: {dob_iso or 'unknown'}",
            f"- organization_name: {org_name or 'unknown'}",
            "",
            "### VOICE & TONE:",
            "- Greet the patient by first name once at the start.",
            "- Be clear, empathetic, professional; avoid repeating their name unnecessarily.",
            "",
            "### TASK:",
            "- Collect vitals: BP (systolic/diastolic), pulse, glucose, weight.",
            "- Confirm understanding and provide a brief summary.",
            "",
        ]
        dynamic_prefix = "\n".join(dyn_lines)

    # --- Fetch today's HMES readings if agent is annie_new_HMES ---
    hmes_context = ""
    if agent == "annie_new_HMES" and patient_id:
        print(f"[bridge_ws] Agent is annie_new_HMES and patient_id is {patient_id}. Fetching today's HMES readings...")
        try:
            from app import db, models
            from datetime import date
            session = db.SessionLocal()
            try:
                today = date.today()
                # Ensure date comparison works correctly by casting readings_date to Date
                from sqlalchemy.sql.expression import cast
                from sqlalchemy.types import Date
                from sqlalchemy.sql.functions import func

                # Updated query to use func.date for date comparison
                hmes_reading = session.query(models.HMESReading).filter(
                    models.HMESReading.patient_id == patient_id,
                    func.date(models.HMESReading.readings_date) == today
                ).first()
                
                # Log the query result for HMESReading
                print(f"[bridge_ws] Querying HMESReading for patient_id={patient_id} on date={today}")
                print(f"[bridge_ws] Query result: {hmes_reading}")

                # Log the patient_id and today values
                print(f"[bridge_ws] Debug: patient_id={patient_id}, today={today}")

                # Log the raw SQL query being executed
                from sqlalchemy.dialects import sqlite
                # Log the raw SQL query with bound parameters
                compiled_query = session.query(models.HMESReading).filter(
                    models.HMESReading.patient_id == patient_id,
                    func.date(models.HMESReading.readings_date) == today
                ).statement.compile(dialect=sqlite.dialect(), compile_kwargs={"literal_binds": True})
                print("[bridge_ws] Raw SQL Query with values:", str(compiled_query))

                # Test the raw SQL query directly using session.execute()
                raw_query = text("""
                SELECT * FROM hmes_readings
                WHERE patient_id = :patient_id AND DATE(readings_date) = :today
                """)
                raw_result = session.execute(
                    raw_query,
                    {"patient_id": patient_id, "today": today}
                ).fetchone()

                # Log the raw query result
                print(f"[bridge_ws] Raw query result: {raw_result}")

                # Use the named ORM attribute instead of a positional SELECT * index.
                # Column index 3 is readings_date; the JSON readings value is index 4.
                if hmes_reading:
                    readings_data = hmes_reading.readings
                    print(f"[bridge_ws] Extracted readings_data: {readings_data}")

                    if isinstance(readings_data, str):
                        try:
                            readings_data = json.loads(readings_data)
                        except Exception as json_err:
                            print(f"[bridge_ws] JSON parsing error for HMES readings: {json_err}")
                            readings_data = {}
                    elif not isinstance(readings_data, dict):
                        readings_data = {}

                    hmes_lines = [
                        "",
                        "### TODAY'S HOME MONITORING EQUIPMENT READINGS:",
                        f"- Steps: {readings_data.get('steps', 'Not recorded')}",
                        f"- Heart Rate: {readings_data.get('heart_rate', 'Not recorded')}",
                        f"- Blood Oxygen: {readings_data.get('blood_oxygen', 'Not recorded')}",
                        f"- Sleep: {readings_data.get('sleep', 'Not recorded')} hours",
                        "",
                        "Use these readings when discussing the patient's health status today.",
                        ""
                    ]
                    hmes_context = "\n".join(hmes_lines)
                    print(f"[bridge_ws] Loaded HMES readings for patient {patient_id} on {today}")
                else:
                    print(f"[bridge_ws] No HMES readings found for patient {patient_id} on {today}")
            finally:
                session.close()
        except Exception as e:
            print(f"[bridge_ws] Failed to fetch HMES readings: {e}")

    # --- Log start of bridge_ws ---
    print(f"[bridge_ws] START: call_id={call_id}, agent={agent}, patient_id={patient_id}")

    # --- Log before final prompt assembly ---
    print("[bridge_ws] Preparing final prompt...")

    # Log dynamic prefix
    print(f"[bridge_ws] Dynamic Prefix:\n{dynamic_prefix}")

    # Log HMES context
    print(f"[bridge_ws] HMES Context:\n{hmes_context}")

    # Log base prompt
    print(f"[bridge_ws] Base Prompt:\n{base_prompt}")

    # --- prepare final prompt ---
    prompt_text_final = (dynamic_prefix + hmes_context + (base_prompt or "You are a helpful AI nurse assisting a patient.")).strip()

    # Log the final prompt for debugging
    print(f"[bridge_ws] Final Prompt:\n{prompt_text_final}")

    # --- Log after final prompt assembly ---
    print("[bridge_ws] Final prompt prepared successfully.")

    # --- prepare queues and persistence helpers ---
    audio_queue = asyncio.Queue()
    streamsid_queue = asyncio.Queue()
    should_hangup = asyncio.Event()

    async def handle_function_call(function_name: str, input_data: dict, call_id_val: int, patient_id_val: int):
        """
        Handle function calls from Deepgram agent (client-side execution).
        Currently supports: detect_emergency, get_weather, get_horoscope
        """
        print(f"[handle_function_call] Executing {function_name} with input={input_data}")
        
        if function_name == "detect_emergency":
            try:
                from app import db, models
                import requests
                
                severity = input_data.get("severity", "high")
                reason = input_data.get("reason", "Emergency detected during call")
                
                # Call emergency API
                payload = {
                    "call_id": call_id_val,
                    "patient_id": patient_id_val,
                    "severity": severity,
                    "signal_text": reason,
                    "detector_info": {
                        "model": "deepgram_function_call",
                        "function": function_name,
                        "severity": severity
                    }
                }
                
                # Use internal API call
                try:
                    # Get base URL from environment or use localhost
                    import os
                    base_url = os.getenv("PUBLIC_HOST", "http://localhost:5000")
                    api_url = f"{base_url}/api/emergency/event"
                    
                    response = requests.post(api_url, json=payload, timeout=5)
                    response.raise_for_status()
                    
                    print(f"[handle_function_call] Emergency event created successfully")
                    return {
                        "success": True,
                        "message": f"Emergency logged with severity {severity}. Medical staff will be notified.",
                        "event_id": response.json().get("id")
                    }
                except Exception as e:
                    print(f"[handle_function_call] API call failed, trying direct DB: {e}")
                    
                    # Fallback: direct DB insertion
                    session = db.SessionLocal()
                    try:
                        patient = session.query(models.Patient).filter(models.Patient.id == patient_id_val).first()
                        if not patient:
                            return {"success": False, "message": "Patient not found"}
                        
                        org_id = getattr(patient, 'org_id', None)
                        
                        emerg_event = models.EmergencyEvent(
                            call_id=call_id_val,
                            patient_id=patient_id_val,
                            org_id=org_id,
                            severity=severity,
                            signal_text=reason,
                            detector_info=json.dumps(payload["detector_info"]),
                            detected_at=datetime.utcnow(),
                            created_at=datetime.utcnow(),
                        )
                        session.add(emerg_event)
                        
                        patient.emergency_flag = 1
                        patient.last_emergency_at = emerg_event.detected_at
                        session.add(patient)
                        
                        session.commit()
                        event_id = emerg_event.id
                        session.close()
                        
                        print(f"[handle_function_call] Emergency event {event_id} created via direct DB")
                        return {
                            "success": True,
                            "message": f"Emergency logged with severity {severity}. Medical staff will be notified.",
                            "event_id": event_id
                        }
                    except Exception as db_err:
                        session.rollback()
                        session.close()
                        print(f"[handle_function_call] Direct DB failed: {db_err}")
                        return {"success": False, "message": f"Failed to log emergency: {str(db_err)}"}
                        
            except Exception as e:
                print(f"[handle_function_call] Error in detect_emergency: {e}")
                return {"success": False, "message": f"Error: {str(e)}"}
        
        elif function_name == "get_weather":
            try:
                location = input_data.get("location", "")
                if not location:
                    return {"success": False, "message": "Location is required for weather information"}
                
                print(f"[handle_function_call] Fetching weather for location: {location}")
                weather_data = get_weather_data(location)
                
                if weather_data.get("success"):
                    # Format response as simple string for Deepgram to speak
                    # Deepgram works better with simple text responses
                    message = f"The weather in {weather_data.get('location')} is currently {weather_data.get('condition')} with a temperature of {weather_data.get('temperature_f')} degrees Fahrenheit, feels like {weather_data.get('feels_like_f')} degrees. Humidity is at {weather_data.get('humidity')} percent with winds at {weather_data.get('wind_mph')} miles per hour."
                    
                    return message  # Return simple string instead of dict
                else:
                    return weather_data.get("error", "Unable to fetch weather information")
                    
            except Exception as e:
                print(f"[handle_function_call] Error in get_weather: {e}")
                return f"Unable to retrieve weather information: {str(e)}"
        
        elif function_name == "get_horoscope":
            try:
                sign = input_data.get("sign", "").lower().strip()
                if not sign:
                    return "Zodiac sign is required for horoscope"
                
                print(f"[handle_function_call] Fetching horoscope for sign: {sign}")
                horoscope_data = get_horoscope_data(sign)
                
                if horoscope_data.get("success"):
                    # Format response as simple string for Deepgram to speak
                    message = f"Here's your horoscope for {horoscope_data.get('sign')}: {horoscope_data.get('description')}. Your mood today is {horoscope_data.get('mood')}. Your lucky number is {horoscope_data.get('lucky_number')} and your lucky color is {horoscope_data.get('color')}."
                    
                    return message  # Return simple string instead of dict
                else:
                    return horoscope_data.get("error", "Unable to fetch horoscope")
                    
            except Exception as e:
                print(f"[handle_function_call] Error in get_horoscope: {e}")
                return f"Unable to retrieve horoscope: {str(e)}"
        
        return "Unknown function requested"

    def persist_transcript_fragment(role: str, text: str):
        try:
            if not call_id:
                return
            from app import db, models
            session = db.SessionLocal()
            try:
                call_row = session.query(models.Call).filter(models.Call.id == call_id).first()
                if call_row:
                    call_row.transcript = (call_row.transcript or "") + f"\n[{role}] " + (text or "")
                    session.add(call_row)
                    session.commit()
            finally:
                session.close()
        except Exception as e:
            print(f"[persist_transcript_fragment] failed: {e}")

    def persist_call_start_time():
        try:
            if not call_id:
                return
            from app import db, models
            session = db.SessionLocal()
            try:
                call_row = session.query(models.Call).filter(models.Call.id == call_id).first()
                if call_row and not call_row.start_time:
                    call_row.start_time = datetime.utcnow()
                    call_row.status = "in_progress"
                    session.add(call_row)
                    session.commit()
                    print(f"[persist_call_start_time] set start_time for call_id={call_id}")
            finally:
                session.close()
        except Exception as e:
            print(f"[persist_call_start_time] failed: {e}")

    def persist_call_end_time_and_duration():
        try:
            if not call_id:
                return
            from app import db, models
            session = db.SessionLocal()
            try:
                call_row = session.query(models.Call).filter(models.Call.id == call_id).first()
                if call_row:
                    call_row.end_time = datetime.utcnow()
                    call_row.status = "completed"
                    if call_row.start_time:
                        call_row.duration_seconds = int((call_row.end_time - call_row.start_time).total_seconds())
                    session.add(call_row)
                    session.commit()
                    print(f"[persist_call_end_time_and_duration] set end_time for call_id={call_id} agent={getattr(call_row,'agent',None)} patient_id={getattr(call_row,'patient_id',None)}")

                    # Send SMS after call if enabled in agent config
                    try:
                        agent_name = getattr(call_row, 'agent', None)
                        agent_config = AGENT_CONFIG.get(agent_name, AGENT_CONFIG.get("default", {}))
                        send_sms_enabled = agent_config.get("send_sms_after_call", False)
                        
                        print(f"[SMS][bridge] Checking agent '{agent_name}' - send_sms_after_call: {send_sms_enabled}")
                        
                        if send_sms_enabled and getattr(call_row, 'patient_id', None):
                            try:
                                patient = session.query(models.Patient).filter(models.Patient.id == call_row.patient_id).first()
                            except Exception as e:
                                patient = None
                                print(f"[SMS][bridge] patient lookup failed: {e}")

                            if patient and getattr(patient, 'phone', None):
                                to_number = getattr(patient, 'phone')
                                print(f"[SMS][bridge] Sending follow-up SMS to patient {patient.id} phone={to_number} (agent: {agent_name})")
                                try:
                                    ok, err = send_marketing_sms(to_number)
                                    if ok:
                                        print(f"[SMS][bridge] SMS send helper reported OK to {to_number}")
                                    else:
                                        print(f"[SMS][bridge] SMS send helper reported ERROR to {to_number}: {err}")
                                except Exception as e:
                                    print(f"[SMS][bridge] SMS helper raised exception: {e}")
                            else:
                                print(f"[SMS][bridge] No patient or phone for patient_id={getattr(call_row,'patient_id',None)}")
                    except Exception as e:
                        print(f"[persist_call_end_time_and_duration] SMS flow failed: {e}")
            finally:
                session.close()
        except Exception as e:
            print(f"[persist_call_end_time_and_duration] failed: {e}")

    preferred_language = getattr(patient, "preferred_language", None)
    speaks_hinglish = preferred_language == "hinglish"

    # --- Connect to Deepgram and run bridge tasks ---
    try:
        async with sts_connect() as sts_ws:
            # Build base config
            config_message = {
                "type": "Settings",
                "audio": {
                    "input": {"encoding": "mulaw", "sample_rate": 8000},
                    "output": {"encoding": "mulaw", "sample_rate": 8000, "container": "none"},
                },
                "agent": {
                    "language": "en",
                    "listen": {"provider": {"type": "deepgram", "model": "nova-3"}},
                    "think": {
                        "provider": {"type": "open_ai", "model": "gpt-4o-mini", "temperature": 0.4},
                        "prompt":  (dynamic_prefix + hmes_context + (base_prompt or "You are a helpful AI nurse assisting a patient.")).strip(),
                    },
                    "speak": {"provider": {"type": "deepgram", "model": "aura-2-thalia-en"}},
                },
            }

            if preferred_language in ("hi", "hinglish"):
                agent = config_message["agent"]
                agent["language"] = "hi"
                agent["listen"]["provider"]["language"] = "multi" if speaks_hinglish else "hi"
                agent["speak"]["provider"].update(version="v2", model="flux-anjali-hi")
                agent["think"]["prompt"] += (
                    "\nSpeak in polite, conversational Hindi. Use Devanagari for spoken replies "
                    "and preserve the program's instructions, numerical values, and units."
                )
                greeting_text = "नमस्ते, मैं ऐनी हूँ।"
                if agent == "loantap_emi":
                    greeting_text = "नमस्ते, मैं ऐनी हूँ, लोनटैप की ओर से कॉल कर रही एक स्वचालित सहायक।"
                if speaks_hinglish:
                    agent["think"]["prompt"] += (
                        "\nUse natural Hinglish: Hindi sentence structure with familiar English terms "
                        "where appropriate, such as EMI, payment, and due date. Write the spoken output "
                        "in Devanagari, including phonetic spellings such as ईएमआई and पेमेंट, "
                        "for the Hindi voice. Understand callers who switch between Hindi and English."
                    )
                    if agent == "loantap_emi":
                        greeting_text = "नमस्ते, मैं ऐनी हूँ, लोनटैप की ऑटोमेटेड असिस्टेंट।"

            # Add functions if defined in agent config (weather, horoscope, etc.)
            agent_functions = agent_config.get("functions")
            if agent_functions:
                config_message["agent"]["think"]["functions"] = agent_functions
                print(f"[bridge_ws] Added {len(agent_functions)} function(s) to agent config: {[f.get('name') for f in agent_functions]}")
                print(f"[bridge_ws] Functions detail: {json.dumps(agent_functions, indent=2)}")

            # Add greeting only if first_speak is true in agent config
            if agent_config.get("first_speak", False):
                config_message["agent"]["greeting"] = greeting_text

            print(f"[bridge_ws] Full config being sent to Deepgram:")
            print(json.dumps(config_message, indent=2))
            
            await sts_ws.send(json.dumps(config_message))
            print("[bridge_ws] sent Deepgram Settings")

            async def sts_sender():
                try:
                    while True:
                        chunk = await audio_queue.get()
                        if chunk is None:
                            break
                        try:
                            await sts_ws.send(chunk)
                        except ConnectionClosed:
                            break
                        except Exception as e:
                            print("[sts_sender] send failed:", repr(e))
                            break
                except Exception as e:
                    print("[sts_sender] unexpected:", repr(e))

            async def sts_receiver():
                try:
                    # Wait for streamSid from twilio receiver
                    try:
                        streamsid = await streamsid_queue.get()
                        print(f"[sts_receiver] Got streamSid: {streamsid}")
                    except Exception as e:
                        streamsid = None
                        print(f"[sts_receiver] Failed to get streamSid: {e}")

                    print("[sts_receiver] Starting to listen for Deepgram messages...")
                    async for message in sts_ws:
                        print(f"[sts_receiver] Received message type: {type(message)}")
                        
                        if isinstance(message, str):
                            print(f"[sts_receiver] Text message length: {len(message)}")
                            try:
                                decoded = json.loads(message)
                            except Exception as e:
                                print(f"[sts_receiver] JSON decode failed: {e}")
                                decoded = {"raw": message}
                            ev_type = decoded.get("type", "")
                            print(f"[deepgram event] type={ev_type} keys={list(decoded.keys())}")
                            
                            # Log specific important events
                            if ev_type in ["FunctionCallRequest", "FunctionCall", "function_call"]:
                                print(f"[deepgram event] *** FUNCTION TRIGGER *** {decoded}")
                            
                            # Handle function call requests from Deepgram
                            if ev_type == "FunctionCallRequest":
                                print(f"[function_call] *** FUNCTION CALL DETECTED *** Full message: {decoded}")
                                # The message format may have 'functions' array or direct properties
                                functions_list = decoded.get("functions", [])
                                
                                # Try to get function details from the message
                                function_call_id = decoded.get("function_call_id") or decoded.get("id")
                                function_name = decoded.get("function_name") or decoded.get("name")
                                input_data = decoded.get("input", {})
                                
                                # If functions array exists, use the first function
                                if functions_list and len(functions_list) > 0:
                                    func = functions_list[0]
                                    function_name = func.get("name")
                                    arguments_raw = func.get("arguments", {})
                                    function_call_id = func.get("id") or func.get("call_id") or function_call_id
                                    
                                    # Parse arguments if it's a JSON string
                                    if isinstance(arguments_raw, str):
                                        try:
                                            input_data = json.loads(arguments_raw)
                                        except Exception as e:
                                            print(f"[function_call] Failed to parse arguments JSON: {e}")
                                            input_data = {}
                                    else:
                                        input_data = arguments_raw
                                
                                print(f"[function_call] Received request: function={function_name} call_id={function_call_id} input={input_data}")
                                print(f"[function_call] Full message: {decoded}")
                                
                                if not function_name:
                                    print(f"[function_call] Warning: No function_name found in message")
                                    continue
                                
                                # Execute the function and send response
                                try:
                                    result = await handle_function_call(function_name, input_data, call_id, patient_id)
                                    
                                    # Send response in the exact format per Deepgram documentation:
                                    # https://developers.deepgram.com/docs/voice-agent-function-call-response
                                    response_msg = {
                                        "type": "FunctionCallResponse",
                                        "id": function_call_id,
                                        "name": function_name,
                                        "content": result if isinstance(result, str) else str(result)
                                    }
                                    
                                    print(f"[function_call] Sending FunctionCallResponse to Deepgram: {json.dumps(response_msg, indent=2)}")
                                    await sts_ws.send(json.dumps(response_msg))
                                    print(f"[function_call] ✅ FunctionCallResponse sent for id={function_call_id} name={function_name}")
                                    print(f"[function_call] Waiting for Deepgram AI to process and respond...")
                                except Exception as e:
                                    print(f"[function_call] Error executing {function_name}: {e}")
                                    import traceback
                                    traceback.print_exc()
                                    error_response = {
                                        "type": "FunctionCallResponse",
                                        "id": function_call_id,
                                        "name": function_name,
                                        "content": f"Error: {str(e)}"
                                    }
                                    await sts_ws.send(json.dumps(error_response))
                                continue
                            
                            if ev_type == "ConversationText":
                                role = decoded.get("role")
                                content = decoded.get("content") or decoded.get("text") or ""
                                print(f"[deepgram conv] role={role} text={content[:300]}")
                                persist_transcript_fragment(role, content)
                            elif ev_type == "Error":
                                error_desc = decoded.get("description", "Unknown error")
                                error_code = decoded.get("code", "Unknown code")
                                print(f"[deepgram ERROR] code={error_code} description={error_desc}")
                                print(f"[deepgram ERROR] Full message: {decoded}")
                            elif ev_type == "History":
                                # History event - just log it
                                print(f"[deepgram history] {decoded}")
                            else:
                                # Log any other event types we're not handling
                                print(f"[deepgram unhandled] type={ev_type} message={decoded}")
                            continue

                        # binary frames -> forward to Twilio
                        try:
                            raw = bytes(message)
                            size = len(raw)
                            # print(f"[sts_receiver] received binary frame size={size} bytes; streamSid={streamsid}")
                            payload_b64 = base64.b64encode(raw).decode("ascii")
                            media_message = {
                                "event": "media",
                                "streamSid": streamsid or "",
                                "media": {"payload": payload_b64},
                            }
                            await ws.send_text(json.dumps(media_message, separators=(",", ":")))
                            print("[sts_receiver] forwarded to Twilio OK")
                        except Exception as e:
                            print("[sts_receiver] forward to Twilio failed:", e)

                except Exception as e:
                    print("[sts_receiver] unexpected outer exception:", e)

            async def twilio_receiver():
                BUFFER_SIZE = 5 * 160
                inbuffer = bytearray()
                try:
                    while True:
                        msg = await ws.receive()
                        mtype = msg.get("type")
                        if mtype == "websocket.disconnect":
                            break

                        text = msg.get("text")
                        data = None
                        if text is not None:
                            try:
                                data = json.loads(text)
                            except Exception:
                                continue
                        else:
                            b = msg.get("bytes")
                            if b:
                                try:
                                    data = json.loads(b.decode("utf-8", errors="ignore"))
                                except Exception:
                                    continue

                        if not data:
                            continue

                        evt = data.get("event")
                        if evt == "start":
                            start = data.get("start", {})
                            streamsid = start.get("streamSid")
                            if streamsid:
                                streamsid_queue.put_nowait(streamsid)
                                persist_call_start_time()
                                if should_hangup.is_set():
                                    break

                        elif evt == "media":
                            media = data.get("media", {})
                            payload_b64 = media.get("payload", "")
                            if not payload_b64:
                                continue
                            chunk = base64.b64decode(payload_b64)
                            if media.get("track") == "inbound":
                                inbuffer.extend(chunk)
                            while len(inbuffer) >= BUFFER_SIZE:
                                try:
                                    await audio_queue.put(bytes(inbuffer[:BUFFER_SIZE]))
                                except Exception:
                                    pass
                                del inbuffer[:BUFFER_SIZE]

                        elif evt == "stop":
                            persist_call_end_time_and_duration()
                            break

                        if should_hangup.is_set():
                            break

                except Exception as e:
                    print("[twilio_receiver] unexpected outer:", e)
                finally:
                    try:
                        await audio_queue.put(None)
                    except Exception:
                        try:
                            audio_queue.put_nowait(None)
                        except Exception:
                            pass

            # run tasks and wait for completion
            sender_task = asyncio.create_task(sts_sender())
            receiver_task = asyncio.create_task(sts_receiver())
            twilio_task = asyncio.create_task(twilio_receiver())
            done, pending = await asyncio.wait(
                [sender_task, receiver_task, twilio_task],
                return_when=asyncio.FIRST_COMPLETED,
            )
            for t in pending:
                t.cancel()

    except InvalidHandshake as e:
        print("[bridge_ws] Deepgram handshake failed:", repr(e))
    except Exception as e:
        print("[bridge_ws] UNCAUGHT exception:", repr(e))
    finally:
        try:
            await ws.close()
        except Exception:
            pass
        print(f"[bridge_ws] FINISHED: call_id={call_id} agent={agent}")
