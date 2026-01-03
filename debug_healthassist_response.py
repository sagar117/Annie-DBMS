#!/usr/bin/env python3
"""
Debug script to see the actual HealthAssist API response structure
"""

import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("HEALTHASSIST_API_KEY")
API_URL = "https://healthassist.wellcaretoday.com/integrations/getHealthData.php"

params = {
    "start_date": "2025-12-04",
    "end_date": "2026-01-03",
    "imei": "353964351338249"
}

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "X-API-Key": API_KEY
}

params["api_key"] = API_KEY

print("Calling HealthAssist API...")
print(f"IMEI: {params['imei']}")
print(f"Date range: {params['start_date']} to {params['end_date']}")
print("="*80)

response = requests.get(API_URL, params=params, headers=headers, timeout=30)

print(f"\nStatus Code: {response.status_code}")
print("="*80)

if response.status_code == 200:
    data = response.json()
    print("\n📦 FULL RESPONSE STRUCTURE:")
    print(json.dumps(data, indent=2))
    print("\n" + "="*80)
    
    print("\n🔍 ANALYSIS:")
    print(f"Response type: {type(data)}")
    
    if isinstance(data, dict):
        print(f"\nTop-level keys: {list(data.keys())}")
        
        if 'users' in data:
            users = data['users']
            print(f"\nNumber of users: {len(users)}")
            
            if users:
                print(f"\n📋 First user structure:")
                first_user = users[0]
                print(json.dumps(first_user, indent=2))
                print(f"\nFirst user keys: {list(first_user.keys())}")
                
                # Look for health data fields
                print("\n🏥 Looking for health data fields...")
                for key in first_user.keys():
                    value = first_user[key]
                    if isinstance(value, (list, dict)):
                        print(f"  - {key}: {type(value)} (length: {len(value) if isinstance(value, list) else 'N/A'})")
                    else:
                        print(f"  - {key}: {value}")
    
    elif isinstance(data, list):
        print(f"\nNumber of items: {len(data)}")
        if data:
            print(f"\nFirst item:")
            print(json.dumps(data[0], indent=2))
    
else:
    print(f"Error: {response.status_code}")
    print(response.text)
