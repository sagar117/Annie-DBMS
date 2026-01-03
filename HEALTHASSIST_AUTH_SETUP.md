# HealthAssist API Authentication Setup

## 🔴 ERROR: 401 Unauthorized

You're getting this error because the HealthAssist API requires authentication, but we haven't provided any credentials.

---

## ✅ Solution: Configure Authentication

### Step 1: Get API Credentials from HealthAssist

**Contact HealthAssist Support** and ask for:
1. API Key
2. OR Username/Password
3. Documentation on authentication method

---

### Step 2: Create Environment File

Create a file named `.env` in the project root:

```bash
cd /Users/sagarpawar/CarifyHealth/Annie-DBMS
nano .env
```

Add the following (choose one method based on what HealthAssist provides):

#### **Option A: API Key Authentication**
```bash
HEALTHASSIST_API_KEY=your_api_key_here
```

#### **Option B: Basic Authentication (Username/Password)**
```bash
HEALTHASSIST_API_USERNAME=your_username
HEALTHASSIST_API_PASSWORD=your_password
```

#### **Option C: Both (if required)**
```bash
HEALTHASSIST_API_KEY=your_api_key_here
HEALTHASSIST_API_USERNAME=your_username
HEALTHASSIST_API_PASSWORD=your_password
```

**Save and close** the file (Ctrl+X, then Y, then Enter)

---

### Step 3: Install python-dotenv (if not already installed)

```bash
pip install python-dotenv
```

Check if it's in requirements.txt:
```bash
cat requirements.txt | grep dotenv
```

If not, add it:
```bash
echo "python-dotenv" >> requirements.txt
pip install -r requirements.txt
```

---

### Step 4: Restart the Server

```bash
# Stop the current server (Ctrl+C)
# Then restart:
uvicorn app.main:app --reload --host 0.0.0.0 --port 5000
```

You should see this warning if no credentials are set:
```
⚠️  No HealthAssist API authentication configured! 
Set HEALTHASSIST_API_KEY or HEALTHASSIST_API_USERNAME/PASSWORD environment variables.
```

---

### Step 5: Test Again

```bash
curl -X POST "http://localhost:5000/api/hmes_readings/sync-healthassist" \
  -H "Content-Type: application/json" \
  -d '{"patient_id": 1}'
```

---

## 🔍 Updated Code Features

The code now supports **multiple authentication methods**:

### 1. **API Key in Headers**
- `Authorization: Bearer YOUR_API_KEY`
- `X-API-Key: YOUR_API_KEY`

### 2. **API Key in Query Parameters**
- `?api_key=YOUR_API_KEY`

### 3. **Basic Authentication**
- Username + Password

### 4. **Better Error Messages**
Now when you get 401, you'll see:
```
"HealthAssist API authentication failed. 
Please configure HEALTHASSIST_API_KEY or 
HEALTHASSIST_API_USERNAME/PASSWORD environment variables. 
Contact HealthAssist support for API credentials."
```

---

## 📋 Example .env File

```bash
# HealthAssist API Configuration
HEALTHASSIST_API_URL=https://healthassist.wellcaretoday.com/integrations/getHealthData.php
HEALTHASSIST_API_KEY=sk_test_1234567890abcdef

# OR use username/password
# HEALTHASSIST_API_USERNAME=your_username
# HEALTHASSIST_API_PASSWORD=your_password

# Other existing environment variables
OPENAI_API_KEY=your_openai_key
DEEPGRAM_API_KEY=your_deepgram_key
# ... etc
```

---

## 🔐 Security Best Practices

### ✅ DO:
- Store credentials in `.env` file
- Add `.env` to `.gitignore`
- Never commit credentials to git
- Use environment variables in production

### ❌ DON'T:
- Hardcode API keys in code
- Share `.env` file publicly
- Commit `.env` to version control

---

## 🧪 Verify Configuration

Create a test script to verify authentication:

```python
# test_healthassist_auth.py
import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("HEALTHASSIST_API_KEY")
USERNAME = os.getenv("HEALTHASSIST_API_USERNAME")
PASSWORD = os.getenv("HEALTHASSIST_API_PASSWORD")

print("🔍 Checking HealthAssist API Configuration...")
print(f"API Key configured: {'✅ Yes' if API_KEY else '❌ No'}")
print(f"Username configured: {'✅ Yes' if USERNAME else '❌ No'}")
print(f"Password configured: {'✅ Yes' if PASSWORD else '❌ No'}")

if not API_KEY and not (USERNAME and PASSWORD):
    print("\n⚠️  WARNING: No authentication configured!")
    print("You will get 401 Unauthorized errors.")
else:
    print("\n✅ Authentication is configured!")
    
# Test API connection
print("\n🔌 Testing HealthAssist API connection...")
headers = {}
auth = None
params = {
    "start_date": "2025-12-04",
    "end_date": "2026-01-03",
    "imei": "353964351338249"
}

if API_KEY:
    headers["Authorization"] = f"Bearer {API_KEY}"
    headers["X-API-Key"] = API_KEY
    params["api_key"] = API_KEY

if USERNAME and PASSWORD:
    auth = (USERNAME, PASSWORD)

try:
    response = requests.get(
        "https://healthassist.wellcaretoday.com/integrations/getHealthData.php",
        params=params,
        headers=headers if headers else None,
        auth=auth,
        timeout=10
    )
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        print("✅ SUCCESS! API authentication working!")
        print(f"Response: {response.json()[:200] if response.text else 'Empty'}")
    elif response.status_code == 401:
        print("❌ FAILED! Still getting 401 Unauthorized")
        print("Check your credentials with HealthAssist support")
    else:
        print(f"⚠️  Unexpected status: {response.status_code}")
        print(f"Response: {response.text[:200]}")
        
except Exception as e:
    print(f"❌ Error: {e}")
```

Run it:
```bash
python test_healthassist_auth.py
```

---

## 📞 Next Steps

1. **Contact HealthAssist** to get API credentials
2. **Add credentials** to `.env` file
3. **Restart server**
4. **Test the API** again

---

## ❓ Common Questions

### Q: Where do I get the API key?
**A:** Contact HealthAssist support or check your account dashboard on their website.

### Q: What if I don't have credentials yet?
**A:** You cannot use the API without authentication. Contact HealthAssist support to get access.

### Q: Can I test without real credentials?
**A:** No, the HealthAssist API requires valid authentication. There's no sandbox or test mode without credentials.

### Q: Is my .env file secure?
**A:** Yes, as long as you:
- Add it to `.gitignore`
- Don't share it publicly
- Keep appropriate file permissions (`chmod 600 .env`)

---

## 📝 Updated Files

The following file has been updated to support authentication:
- `app/api/hmes_readings.py` - Added authentication support

---

**Status**: ⏸️ **Waiting for HealthAssist API credentials**

Once you have the credentials, add them to `.env` and restart the server!
