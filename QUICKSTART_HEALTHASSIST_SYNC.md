# Quick Start Guide - HealthAssist Sync API

## 🚀 Getting Started in 3 Steps

### Step 1: Ensure Patient Has IMEI Number
Make sure your patient record has an `imei_number` configured:

```sql
-- Check if patient has IMEI
SELECT id, name, imei_number FROM patients WHERE id = 1;

-- If not, add IMEI number
UPDATE patients SET imei_number = 353964351338249 WHERE id = 1;
```

Or via API:
```bash
curl -X PATCH "http://localhost:5000/api/patients/1" \
  -H "Content-Type: application/json" \
  -d '{"imei_number": 353964351338249}'
```

---

### Step 2: Start the Server
```bash
cd /Users/sagarpawar/CarifyHealth/Annie-DBMS
uvicorn app.main:app --reload --host 0.0.0.0 --port 5000
```

---

### Step 3: Sync HealthAssist Data

#### Option A: Using the Test Script
```bash
python test_healthassist_sync.py
```
Then select option 1 and enter your patient ID.

#### Option B: Direct API Call
```bash
curl -X POST "http://localhost:5000/api/hmes_readings/sync-healthassist" \
  -H "Content-Type: application/json" \
  -d '{"patient_id": 1}'
```

#### Option C: Python Code
```python
import requests

response = requests.post(
    "http://localhost:5000/api/hmes_readings/sync-healthassist",
    json={"patient_id": 1}
)

result = response.json()
print(f"Status: {result['status']}")
print(f"New readings: {result['new_readings_count']}")
print(f"Message: {result['message']}")
```

---

## ✅ Expected Output

### First Sync (New Data)
```json
{
  "status": "success",
  "message": "Successfully synced 30 readings",
  "patient_id": 1,
  "patient_name": "John Doe",
  "imei_number": 353964351338249,
  "synced_dates": ["2025-12-04", "2025-12-05", ...],
  "new_readings_count": 30,
  "updated_readings_count": 0,
  "skipped_readings_count": 0
}
```

### Subsequent Sync (Up to Date)
```json
{
  "status": "up_to_date",
  "message": "All readings are already in sync",
  "patient_id": 1,
  "patient_name": "John Doe",
  "imei_number": 353964351338249,
  "synced_dates": [],
  "new_readings_count": 0,
  "updated_readings_count": 0,
  "skipped_readings_count": 30
}
```

---

## 🔍 Verify Synced Data

Check the database:
```sql
SELECT 
    patient_id,
    readings_date,
    readings,
    created_at
FROM hmes_readings
WHERE patient_id = 1
ORDER BY readings_date DESC
LIMIT 10;
```

Or via API:
```bash
curl "http://localhost:5000/api/hmes_readings/?patient_id=1&limit=10"
```

---

## 📋 Common Use Cases

### 1. Sync Specific Patient
```bash
curl -X POST "http://localhost:5000/api/hmes_readings/sync-healthassist" \
  -H "Content-Type: application/json" \
  -d '{"patient_id": 123}'
```

### 2. Sync by IMEI (When You Don't Know Patient ID)
```bash
curl -X POST "http://localhost:5000/api/hmes_readings/sync-healthassist" \
  -H "Content-Type: application/json" \
  -d '{"imei_number": 353964351338249}'
```

### 3. Automated Daily Sync (Cron Job)
Add to crontab:
```bash
# Sync every day at 2 AM
0 2 * * * curl -X POST "http://localhost:5000/api/hmes_readings/sync-healthassist" -H "Content-Type: application/json" -d '{"patient_id": 1}'
```

---

## ⚠️ Troubleshooting

### Error: "Patient not found"
- Check patient ID is correct
- Verify patient exists in database

### Error: "does not have an IMEI number configured"
- Add IMEI number to patient record (see Step 1)

### Error: "HealthAssist API request timed out"
- Check internet connectivity
- Verify HealthAssist service is accessible
- Try again later

### No New Data
- HealthAssist may not have data for this IMEI
- Data may already be synced (check database)
- Verify IMEI number is correct

---

## 📊 Monitoring Sync Status

Create a simple monitoring script:
```python
import requests
from datetime import datetime

def check_sync_status(patient_id):
    response = requests.post(
        "http://localhost:5000/api/hmes_readings/sync-healthassist",
        json={"patient_id": patient_id}
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"[{datetime.now()}] Patient {patient_id}: {data['status']}")
        print(f"  New: {data['new_readings_count']}, "
              f"Updated: {data['updated_readings_count']}, "
              f"Skipped: {data['skipped_readings_count']}")
        return True
    else:
        print(f"[{datetime.now()}] Patient {patient_id}: ERROR - {response.json()['detail']}")
        return False

# Check multiple patients
for patient_id in [1, 2, 3]:
    check_sync_status(patient_id)
```

---

## 🎯 Integration Examples

### Frontend (React/Next.js)
```javascript
const syncHealthData = async (patientId) => {
  try {
    const response = await fetch('/api/hmes_readings/sync-healthassist', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ patient_id: patientId })
    });
    
    const data = await response.json();
    
    if (response.ok) {
      console.log('Sync successful:', data);
      alert(`Synced ${data.new_readings_count} new readings!`);
    } else {
      console.error('Sync failed:', data.detail);
      alert(`Sync failed: ${data.detail}`);
    }
  } catch (error) {
    console.error('Error:', error);
    alert('Failed to sync health data');
  }
};
```

### Background Task (Python)
```python
from apscheduler.schedulers.background import BackgroundScheduler
import requests

def sync_all_patients():
    """Sync all patients with IMEI numbers"""
    # Get all patients with IMEI
    patients = get_patients_with_imei()  # Your DB query
    
    for patient in patients:
        try:
            response = requests.post(
                "http://localhost:5000/api/hmes_readings/sync-healthassist",
                json={"patient_id": patient.id},
                timeout=60
            )
            if response.status_code == 200:
                print(f"✅ Synced patient {patient.id}")
            else:
                print(f"❌ Failed patient {patient.id}: {response.json()['detail']}")
        except Exception as e:
            print(f"❌ Error syncing patient {patient.id}: {e}")

# Schedule sync every 6 hours
scheduler = BackgroundScheduler()
scheduler.add_job(sync_all_patients, 'interval', hours=6)
scheduler.start()
```

---

## 📖 Next Steps

1. ✅ Test the API with a real patient
2. ✅ Verify data is syncing correctly
3. ✅ Set up automated sync if needed
4. ✅ Monitor sync logs
5. ✅ Integrate with your frontend

For more details, see:
- **Full API Documentation**: `HEALTHASSIST_SYNC_API.md`
- **Implementation Details**: `IMPLEMENTATION_SUMMARY.md`

---

**Need Help?** Check the logs or contact support.

**API Status**: ✅ Ready to use!
