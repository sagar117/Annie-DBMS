# HealthAssist Sync Implementation Summary

## ✅ Implementation Complete

### Files Modified/Created:

1. **`app/schemas.py`** - Added new schemas:
   - `HealthAssistSyncRequest` - Request schema for sync endpoint
   - `HealthAssistSyncResponse` - Response schema with detailed sync statistics

2. **`app/api/hmes_readings.py`** - Added new endpoint:
   - `POST /api/hmes_readings/sync-healthassist` - Main sync endpoint
   - Imports: Added `timedelta`, `requests` for API calls

3. **`HEALTHASSIST_SYNC_API.md`** - Complete API documentation

4. **`test_healthassist_sync.py`** - Test script for the API

---

## 🎯 Implementation Details

### Endpoint
```
POST /api/hmes_readings/sync-healthassist
```

### Key Features

✅ **Flexible Patient Lookup**
- Accepts either `patient_id` or `imei_number`
- Automatically validates patient exists and has IMEI configured

✅ **Automatic Date Range**
- Start Date: 1 month ago (30 days)
- End Date: Today
- Configurable through HealthAssist API

✅ **Smart Data Sync**
- Compares existing readings before updating
- Skips identical data to avoid unnecessary updates
- Updates changed data
- Creates new readings for missing dates

✅ **Comprehensive Error Handling**
- Patient not found (404)
- Missing IMEI number (400)
- HealthAssist API timeout (504)
- HealthAssist API connection errors (502)
- Invalid response format (502)
- Database errors (500)

✅ **Detailed Response Statistics**
- New readings count
- Updated readings count
- Skipped readings count
- List of synced dates
- Overall sync status

---

## 📊 Data Flow

```
Request → Validate Patient → Check IMEI → Call HealthAssist API
    ↓
Parse Response → For each reading:
    ↓
Check if exists in DB → Compare data
    ↓
Identical? → Skip
Different? → Update
Missing? → Create New
    ↓
Commit all changes → Return statistics
```

---

## 🔧 Configuration

### Environment Variables (Optional)
While not required currently, you can add these for future configuration:
```
HEALTHASSIST_API_URL=https://healthassist.wellcaretoday.com/integrations/getHealthData.php
HEALTHASSIST_API_TIMEOUT=30
```

### HealthAssist API Integration
- **URL**: `https://healthassist.wellcaretoday.com/integrations/getHealthData.php`
- **Method**: GET
- **Parameters**:
  - `start_date` (YYYY-MM-DD)
  - `end_date` (YYYY-MM-DD)
  - `imei` (patient's IMEI number)
- **Timeout**: 30 seconds

---

## 📝 Example Request/Response

### Request
```bash
curl -X POST "http://localhost:5000/api/hmes_readings/sync-healthassist" \
  -H "Content-Type: application/json" \
  -d '{"patient_id": 1}'
```

### Success Response
```json
{
  "status": "success",
  "message": "Successfully synced 25 readings",
  "patient_id": 1,
  "patient_name": "John Doe",
  "imei_number": 353964351338249,
  "synced_dates": [
    "2025-12-04",
    "2025-12-05",
    "2025-12-06"
  ],
  "new_readings_count": 20,
  "updated_readings_count": 5,
  "skipped_readings_count": 0,
  "readings": null
}
```

---

## 🧪 Testing

### Using the Test Script
```bash
python test_healthassist_sync.py
```

The script provides options to:
1. Test by patient_id
2. Test by IMEI number
3. Test error cases
4. Run all tests

### Manual Testing
```python
import requests

# Test sync
response = requests.post(
    "http://localhost:5000/api/hmes_readings/sync-healthassist",
    json={"patient_id": 1}
)
print(response.json())
```

---

## 🔍 Data Mapping

The API maps HealthAssist fields to HMES reading fields:

| HealthAssist | HMES Field | Type |
|-------------|------------|------|
| `date` or `reading_date` | `readings_date` | datetime |
| `steps` | `steps` | int |
| `heart_rate` or `heartRate` | `heart_rate` | int |
| `blood_oxygen` or `spo2` or `oxygen` | `blood_oxygen` | int |
| `sleep` | `sleep` | float (hours) |

---

## ⚠️ Important Notes

1. **IMEI Requirement**: Patient must have an IMEI number configured in the database
2. **Date Comparison**: Uses date-only comparison (ignores time) when checking for duplicates
3. **Data Storage**: Readings are stored as JSON strings in the database
4. **Timezone**: All timestamps are stored in UTC
5. **API Timeout**: 30-second timeout for HealthAssist API requests
6. **Rate Limiting**: Consider adding rate limiting for production use

---

## 🚀 Next Steps

### Recommended Enhancements:
1. **Scheduled Sync**: Add cron job or background task for automatic daily sync
2. **Batch Sync**: Sync multiple patients at once
3. **Webhooks**: Receive real-time updates from HealthAssist
4. **Caching**: Cache HealthAssist responses to reduce API calls
5. **Rate Limiting**: Add rate limiting to prevent API abuse
6. **Authentication**: Add API key authentication for HealthAssist calls
7. **Retry Logic**: Add exponential backoff for failed API calls
8. **Notifications**: Send alerts when sync fails or patient has no recent data

### Production Checklist:
- [ ] Add monitoring/logging for sync operations
- [ ] Set up alerts for sync failures
- [ ] Configure rate limiting
- [ ] Add API key management
- [ ] Test with real HealthAssist data
- [ ] Document HealthAssist API response format
- [ ] Add unit tests
- [ ] Add integration tests
- [ ] Performance testing with large datasets

---

## 📚 Related Files

- Schema definitions: `app/schemas.py`
- API endpoint: `app/api/hmes_readings.py`
- Database models: `app/models.py`
- Documentation: `HEALTHASSIST_SYNC_API.md`
- Test script: `test_healthassist_sync.py`

---

## 💡 Usage Tips

1. **First Time Setup**: Ensure patient has `imei_number` field populated
2. **Testing**: Use the test script to verify connectivity
3. **Monitoring**: Check response statistics to track sync health
4. **Troubleshooting**: Check logs for detailed error messages
5. **Performance**: Sync runs for 30 days of data, may take a few seconds

---

## ❓ Troubleshooting

### Patient not found
- Verify patient exists in database
- Check patient_id or imei_number is correct

### No IMEI number configured
- Add IMEI number to patient record in database

### HealthAssist API timeout
- Check network connectivity
- Verify HealthAssist service is running
- Consider increasing timeout value

### No data returned
- Verify IMEI number is correct
- Check if HealthAssist has data for the patient
- Verify date range parameters

---

**Implementation Date**: January 3, 2026  
**Status**: ✅ Complete and Ready for Testing
