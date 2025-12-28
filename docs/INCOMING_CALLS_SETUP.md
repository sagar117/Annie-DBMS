# Incoming Calls Setup Guide

## Overview
This guide explains how to configure your Twilio or SignalWire phone number to receive incoming calls and connect them to Annie.

## Implementation Details

### What Happens on an Incoming Call?
1. Someone calls your Twilio/SignalWire number
2. Twilio/SignalWire makes a webhook request to your server at `/api/calls/incoming`
3. The server:
   - Looks up the caller's phone number in the Patient database
   - Creates a Call record (links to patient if found)
   - Returns TwiML to connect the call to Annie via WebSocket
4. Annie answers using the `annie_RPM` agent by default
5. Conversation proceeds normally with transcript/readings saved

### Patient Matching
- **Known Patient**: If the caller's phone number matches a patient record, the call is linked to that patient and their org
- **Unknown Caller**: If no patient found, the call is still accepted using the first org in the database as default

## Twilio Configuration

### Step 1: Get Your Webhook URL
Your webhook URL is:
```
https://<your-domain>/api/calls/incoming
```

Example:
```
https://app.carify.health/api/calls/incoming
```

### Step 2: Configure Twilio Number

1. Log in to [Twilio Console](https://console.twilio.com/)
2. Go to **Phone Numbers** → **Manage** → **Active Numbers**
3. Click on the phone number you want to configure
4. Scroll to **Voice Configuration** section
5. Under "A CALL COMES IN":
   - Set webhook URL: `https://app.carify.health/api/calls/incoming`
   - Set method: **HTTP POST** (recommended) or GET
6. Click **Save**

### Step 3: Test
Call your Twilio number from a phone and verify:
- Annie answers the call
- Conversation works normally
- Call record is created in database
- Transcript is saved

## SignalWire Configuration

### Step 1: Get Your Webhook URL
Same as Twilio:
```
https://app.carify.health/api/calls/incoming
```

### Step 2: Configure SignalWire Number

1. Log in to [SignalWire Dashboard](https://signalwire.com/signin)
2. Go to **Phone Numbers**
3. Click on the phone number you want to configure
4. Under **Voice Settings**:
   - Set "When a call comes in": **Webhook**
   - Webhook URL: `https://app.carify.health/api/calls/incoming`
   - Method: **POST** (recommended)
5. Click **Save**

### Step 3: Test
Call your SignalWire number and verify Annie answers.

## Troubleshooting

### Call Not Connecting
- Check that your server is accessible from the internet (not localhost)
- Verify the webhook URL is correct and uses HTTPS
- Check server logs for incoming webhook requests
- Ensure PUBLIC_HOST environment variable is set correctly

### Annie Not Responding
- Check WebSocket connection is working (`wss://` URL)
- Verify DEEPGRAM_API_KEY is set
- Check logs for WebSocket bridge errors

### Patient Not Found
- The call will still connect using default org
- Add patient with matching phone number to link future calls
- Check phone number format matches exactly (E.164 format: +1234567890)

### View Logs
Check server logs for detailed information:
```bash
# Look for these log entries:
[incoming] Received call from +1234567890...
[incoming] Found patient: John Doe (ID: 123)
[incoming] Created call record with ID=456
[incoming] Returning TwiML with stream_url=...
```

## Database Schema
The Call record created includes:
- `org_id`: Organization ID (from patient or default)
- `patient_id`: Patient ID if found, NULL if unknown caller
- `agent`: Always "annie_RPM" for incoming calls
- `status`: "initiated" when call starts
- `twilio_call_sid`: Twilio/SignalWire Call SID
- `transcript`: Filled after call completes
- Other fields: start_time, end_time, summary, readings

## Security Considerations

### Validate Twilio Requests (Optional Enhancement)
For production, you may want to verify requests are actually from Twilio:
- Check the `X-Twilio-Signature` header
- Use Twilio's validation library
- See: https://www.twilio.com/docs/usage/security#validating-requests

### Unknown Caller Handling
Current implementation accepts all calls. You can modify to:
- Reject unknown callers
- Play a different message for unknown callers
- Require caller to enter patient ID via DTMF

## Next Steps

1. Configure your Twilio/SignalWire number using the steps above
2. Test with a known patient phone number
3. Test with an unknown phone number
4. Monitor logs and database to verify calls are recorded correctly
5. Optionally customize greeting or agent selection logic

## Endpoint Reference

**URL**: `POST /api/calls/incoming` (also accepts GET)

**Request Parameters** (from Twilio/SignalWire):
- `From`: Caller's phone number
- `To`: Your Twilio/SignalWire number
- `CallSid`: Unique call identifier

**Response**: TwiML XML to connect call to WebSocket

**Example TwiML Response**:
```xml
<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Connect>
    <Stream url="wss://app.carify.health/ws/123?agent=annie_RPM"/>
  </Connect>
</Response>
```
