# app/main.py
import logging
import json
import traceback
from typing import Optional
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

# Initialize ToDo database
from app import db_todo
db_todo.init_db()

#from app.api import email_transcripts  # add import

#app.include_router(email_transcripts.router)  # include router


logger = logging.getLogger("annie.main")
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Annie Backend")

from app.api import email_transcripts  # add import
from app.api import auth
from app.api import patients_import
from app.api import emergency
from app.api import reports
from app.api import todo
from app.api import users
from app.api import scheduler
app.include_router(patients_import.router)
app.include_router(auth.router)
app.include_router(email_transcripts.router)  # include router
app.include_router(emergency.router)
app.include_router(reports.router)
app.include_router(todo.router)
app.include_router(users.router)
app.include_router(scheduler.router)


# CORS (adjust allowed_origins for production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Include API routers (defensive import + logging) ---
print("[main] starting router include check...")
try:
    from app.api import calls, patients, orgs, analytics, roles, hmes_readings  # type: ignore
    print("[main] imported app.api modules OK")
except Exception as e:
    print("[main] failed importing app.api:", repr(e))
    traceback.print_exc()
    calls = patients = analytics=orgs = roles= hmes_readings = None  # type: ignore

for name, mod in (("calls", calls), ("patients", patients), ("orgs", orgs), ("analytics", analytics), ("roles", roles), ("hmes_readings", hmes_readings),):
    if mod is None:
        print(f"[main] router module {name} is None, skipping include")
    else:
        try:
            app.include_router(mod.router)
            print(f"[main] included router: /api/{name}")
        except Exception as e:
            print(f"[main] include_router failed for {name}: {repr(e)}")
            traceback.print_exc()

# -------------------------------
# Legacy backward-compatible endpoint for Twilio
# -------------------------------
from fastapi import Request
from app.api.calls import _handle_incoming_call

@app.api_route("/twilio/{agent}", methods=["GET", "POST"])
async def legacy_twilio_webhook(agent: str, request: Request):
    """
    Backward-compatible endpoint for legacy Twilio webhook URLs.
    Example: /twilio/annie_RPM
    Delegates to the shared incoming call handler with specified agent.
    """
    logger.info(f"[legacy_twilio] Received call for agent={agent}")
    return await _handle_incoming_call(request, agent_override=agent)

# Simple health-check
@app.get("/health")
def health():
    return {"status": "ok"}


# Robust websocket endpoint:
# Accept both /ws and /ws/<anything...> and preserve raw_path (percent-encoded parts).
@app.websocket("/ws")
@app.websocket("/ws/{tail:path}")
async def websocket_endpoint(websocket: WebSocket, tail: str = ""):
    """
    WebSocket endpoint that preserves the full raw ASGI path + querystring, then
    delegates to bridge_ws(ws, path_arg).
    This ensures percent-encoded segments (like call_id%3D70) are preserved.
    """
    print(f"[WS] ===== WebSocket connection attempt, tail={tail} =====")
    
    try:
        await websocket.accept()
        print(f"[WS] WebSocket accepted successfully")
    except Exception as e:
        print(f"[WS] ERROR: Failed to accept WebSocket: {e}")
        import traceback
        traceback.print_exc()
        return

    # Build raw path_arg from ASGI scope to preserve percent-encoding + querystring
    try:
        raw_path = websocket.scope.get("raw_path")
        if isinstance(raw_path, (bytes, bytearray)):
            raw_path = raw_path.decode("utf-8", errors="ignore")
        if not raw_path:
            raw_path = websocket.scope.get("path", "/ws")
        raw_qs = websocket.scope.get("query_string", b"")
        if raw_qs:
            try:
                qs = raw_qs.decode("utf-8", errors="ignore")
                path_arg = raw_path + "?" + qs
            except Exception:
                path_arg = raw_path
        else:
            path_arg = raw_path
    except Exception:
        path_arg = "/ws"

    print(f"[WS] Built path_arg: {path_arg}")
    logger.info("WebSocket connected: path_arg=%s", path_arg)

    # Lazy import of the bridge to avoid circular imports at module load time
    try:
        from app.services.deepgram_handler import bridge_ws  # type: ignore
        print(f"[WS] bridge_ws imported successfully")
    except Exception as e:
        print(f"[WS] ERROR: bridge_ws import failed: {e}")
        logger.exception("bridge_ws import failed: %s", e)
        bridge_ws = None  # type: ignore

    if bridge_ws is None:
        print(f"[WS] ERROR: bridge_ws is None, closing connection")
        try:
            # send a small JSON error message to client before closing
            await websocket.send_text(json.dumps({"error": "bridge_ws_unavailable"}))
        except Exception:
            pass
        await websocket.close()
        return

    try:
        await bridge_ws(websocket, path_arg)
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected (client)")
        try:
            await websocket.close()
        except Exception:
            pass
    except Exception as e:
        logger.exception("Error in bridge_ws: %s", e)
        try:
            await websocket.close()
        except Exception:
            pass
