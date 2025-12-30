# Simple Outbound Call API - Quick Reference

## Overview
The `/api/calls/outbound-simple` endpoint allows you to initiate outbound calls **without requiring** org_id, patient_id, or any database setup.

## Endpoint

**URL:** `POST /api/calls/outbound-simple`

**Purpose:** Initiate quick outbound calls for testing, demos, or non-patient scenarios

## Request Format

### Minimal Request (only phone number required)
```json
POST /api/calls/outbound-simple
Content-Type: application/json

{
  "to_number": "+15551234567"
}
```

### Full Request (all options)
```json
POST /api/calls/outbound-simple
Content-Type: application/json

{
  "to_number": "+15551234567",
  "agent": "annie_RPM",
  "from_number": "+15559876543"
}
```

### Parameters

| Parameter | Type | Required | Description | Default |
|-----------|------|----------|-------------|---------|
| `to_number` | string | **Yes** | Destination phone number in E.164 format (+1234567890) | - |
| `agent` | string | No | Agent/script to use (annie_RPM, annie_HMES, etc.) | `annie_RPM` |
| `from_number` | string | No | Caller ID number | Provider default from env |

## Response Format

### Success Response (200 OK)
```json
{
  "status": "initiated",
  "to_number": "+15551234567",
  "agent": "annie_RPM",
  "provider": "twilio",
  "twilio_call_sid": "CA1234567890abcdef1234567890abcdef"
}
```

### Error Response (400 Bad Request)
```json
{
  "detail": "to_number is required"
}
```

### Error Response (500 Internal Server Error)
```json
{
  "detail": "Failed to initiate call: <error message>"
}
```

## Examples

### cURL Example
```bash
curl -X POST https://app.carify.health/api/calls/outbound-simple \
  -H "Content-Type: application/json" \
  -d '{
    "to_number": "+15551234567",
    "agent": "annie_RPM"
  }'
```

### Python Example
```python
import requests

response = requests.post(
    "https://app.carify.health/api/calls/outbound-simple",
    json={
        "to_number": "+15551234567",
        "agent": "annie_RPM"
    }
)

print(response.json())
# Output: {'status': 'initiated', 'to_number': '+15551234567', ...}
```

### JavaScript Example
```javascript
fetch('https://app.carify.health/api/calls/outbound-simple', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    to_number: '+15551234567',
    agent: 'annie_RPM'
  })
})
.then(res => res.json())
.then(data => console.log(data));
```

## Use Cases

### 1. Quick Testing
Test Annie agents without creating patient/org records:
```json
{
  "to_number": "+15551234567",
  "agent": "annie_test"
}
```

### 2. Demo Calls
Make demo calls to prospects:
```json
{
  "to_number": "+15551234567",
  "agent": "annie_RPM",
  "from_number": "+15559876543"
}
```

### 3. Support Calls
Call customers for support (non-patient):
```json
{
  "to_number": "+15551234567",
  "agent": "annie_support"
}
```

## Comparison with Regular Outbound API

| Feature | `/outbound-simple` | `/outbound` |
|---------|-------------------|-------------|
| Requires org_id | ❌ No | ✅ Yes |
| Requires patient_id | ❌ No | ✅ Yes |
| Database lookup | ❌ No | ✅ Yes |
| Database write upfront | ❌ No | ✅ Yes |
| Returns call_id | ❌ No | ✅ Yes |
| Speed | ⚡ Faster | Slower |
| Use case | Testing, demos, quick calls | Patient care calls |

## How It Works

1. **Request received** - API validates `to_number` parameter
2. **No DB interaction** - Skips all database operations
3. **TwiML generated** - Creates TwiML URL with call metadata in query params
4. **Call initiated** - Twilio/SignalWire dials the number
5. **WebSocket connects** - Call connects to Annie via WebSocket
6. **Call record created** - Bridge creates Call record when WebSocket connects (not upfront)
7. **Conversation proceeds** - Normal Annie conversation flow

## Phone Number Format

**Always use E.164 format:**
- ✅ Good: `+15551234567` (country code + number)
- ❌ Bad: `5551234567` (missing country code)
- ❌ Bad: `+1 (555) 123-4567` (contains formatting)

## Notes

- Call records are created by the WebSocket bridge (not upfront like regular outbound)
- If the WebSocket never connects, no Call record is created
- For patient care calls with full tracking, use `/api/calls/outbound` instead
- This endpoint is perfect for testing, demos, and non-critical calls

## Troubleshooting

### Call Not Connecting
- Verify phone number is in E.164 format
- Check Twilio/SignalWire credentials are configured
- Verify PUBLIC_HOST environment variable is set

### No Call Record in Database
- This is normal - call record is created when WebSocket connects
- If call never connects to WebSocket, no record is created
- Check WebSocket bridge logs for errors

### Wrong Agent Responding
- Check the `agent` parameter in your request
- Verify the agent name matches a configured agent (annie_RPM, annie_HMES, etc.)

## Server Logs

Successful call logs should show:
```
[outbound-simple] provider=twilio to=+15551234567 agent=annie_RPM url=https://...
[outbound-simple] Call initiated successfully, sid=CA1234567890...
[twiml/simple] agent=annie_RPM to=+15551234567 direction=outbound
[twiml/simple] Returning TwiML with stream_url=wss://app.carify.health/ws?...
```

## Related Documentation

- [Incoming Calls Setup](./INCOMING_CALLS_SETUP.md)
- [Weather & Horoscope Functions](./WEATHER_HOROSCOPE_FUNCTIONS.md)
- Main README: [README.md](../README.md)
