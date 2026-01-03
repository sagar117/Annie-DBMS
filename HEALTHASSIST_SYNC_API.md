# HealthAssist Sync API Documentation

## Overview
This API endpoint syncs health data from the HealthAssist server for patients with registered IMEI numbers.

## Endpoint
```
POST /api/hmes_readings/sync-healthassist
```

## Features
- Automatically fetches data from 1 month ago to today
- Compares with existing readings to avoid duplicates
- Updates existing readings if data has changed
- Skips identical readings
- Returns detailed sync statistics

## Request Body

### Option 1: Using Patient ID
```json
{
  "patient_id": 123
}
```

### Option 2: Using IMEI Number
```json
{
  "imei_number": 353964351338249
}
```

**Note**: At least one identifier (patient_id or imei_number) must be provided. If both are provided, patient_id takes precedence.

## Response Format

```json
{
  "status": "success",
  "message": "Successfully synced 15 readings",
  "patient_id": 123,
  "patient_name": "John Doe",
  "imei_number": 353964351338249,
  "synced_dates": [
    "2025-12-04",
    "2025-12-05",
    "2025-12-06"
  ],
  "new_readings_count": 12,
  "updated_readings_count": 3,
  "skipped_readings_count": 0,
  "readings": null
}
```

## Response Status Values
- `"success"`: New readings synced successfully
- `"up_to_date"`: All readings are already in sync
- `"partial"`: Some readings synced, some skipped
- `"error"`: An error occurred during sync

## Error Responses

### 400 - Bad Request
```json
{
  "detail": "Either patient_id or imei_number must be provided"
}
```
or
```json
{
  "detail": "Patient John Doe (ID: 123) does not have an IMEI number configured"
}
```

### 404 - Not Found
```json
{
  "detail": "Patient not found with provided patient_id"
}
```

### 502 - Bad Gateway
```json
{
  "detail": "Failed to fetch data from HealthAssist API: Connection error"
}
```

### 504 - Gateway Timeout
```json
{
  "detail": "HealthAssist API request timed out"
}
```

## Example Usage

### cURL
```bash
curl -X POST "http://localhost:5000/api/hmes_readings/sync-healthassist" \
  -H "Content-Type: application/json" \
  -d '{"patient_id": 123}'
```

### Python
```python
import requests

response = requests.post(
    "http://localhost:5000/api/hmes_readings/sync-healthassist",
    json={"patient_id": 123}
)
print(response.json())
```

### JavaScript
```javascript
fetch('http://localhost:5000/api/hmes_readings/sync-healthassist', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({ patient_id: 123 })
})
  .then(response => response.json())
  .then(data => console.log(data));
```

## Data Processing Logic

1. **Lookup Patient**: Finds patient by patient_id or imei_number
2. **Validate IMEI**: Ensures patient has an IMEI number configured
3. **Calculate Date Range**: Sets start_date = today - 30 days, end_date = today
4. **Call HealthAssist API**: 
   - URL: `https://healthassist.wellcaretoday.com/integrations/getHealthData.php`
   - Parameters: `start_date`, `end_date`, `imei`
5. **Process Each Reading**:
   - Parse date and health metrics
   - Check if reading exists for that date
   - If exists and identical: skip
   - If exists and different: update
   - If doesn't exist: create new
6. **Commit Changes**: Save all new/updated readings to database
7. **Return Statistics**: Provide counts and sync status

## HealthAssist Data Mapping

The API maps HealthAssist response fields to HMES reading fields:

| HealthAssist Field | HMES Field | Notes |
|-------------------|------------|-------|
| `date` or `reading_date` | `readings_date` | Required |
| `steps` | `steps` | Optional |
| `heart_rate` or `heartRate` | `heart_rate` | Optional |
| `blood_oxygen` or `spo2` or `oxygen` | `blood_oxygen` | Optional |
| `sleep` | `sleep` | Optional (in hours) |

## Notes

- The API has a 30-second timeout for HealthAssist requests
- Duplicate detection is based on exact date match (compares dates, not datetime)
- Data comparison is done by converting both old and new data to dictionaries and comparing
- If HealthAssist returns empty data or invalid format, status will be "up_to_date"
- All timestamps are stored in UTC
