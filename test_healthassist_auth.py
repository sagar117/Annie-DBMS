#!/usr/bin/env python3
"""
Test script to verify HealthAssist API authentication configuration
"""

import os
import sys
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def main():
    print("="*70)
    print("🔍 HealthAssist API Authentication Configuration Check")
    print("="*70)
    
    # Check configuration
    API_KEY = os.getenv("HEALTHASSIST_API_KEY")
    USERNAME = os.getenv("HEALTHASSIST_API_USERNAME")
    PASSWORD = os.getenv("HEALTHASSIST_API_PASSWORD")
    API_URL = os.getenv(
        "HEALTHASSIST_API_URL",
        "https://healthassist.wellcaretoday.com/integrations/getHealthData.php"
    )
    
    print("\n📋 Configuration Status:")
    print(f"   API URL: {API_URL}")
    print(f"   API Key configured: {'✅ Yes' if API_KEY else '❌ No'}")
    print(f"   Username configured: {'✅ Yes' if USERNAME else '❌ No'}")
    print(f"   Password configured: {'✅ Yes' if PASSWORD else '❌ No'}")
    
    if not API_KEY and not (USERNAME and PASSWORD):
        print("\n" + "="*70)
        print("⚠️  WARNING: No authentication configured!")
        print("="*70)
        print("\nYou WILL get 401 Unauthorized errors from HealthAssist API.")
        print("\n📝 To fix this:")
        print("   1. Copy .env.example to .env")
        print("   2. Add your HealthAssist API credentials")
        print("   3. Restart the server")
        print("\nContact HealthAssist support to get API credentials.")
        print("="*70)
        return
    
    print("\n✅ Authentication credentials found!")
    
    # Test API connection
    print("\n" + "="*70)
    print("🔌 Testing HealthAssist API Connection...")
    print("="*70)
    
    # Prepare request
    headers = {}
    auth = None
    params = {
        "start_date": "2025-12-04",
        "end_date": "2026-01-03",
        "imei": "353964351338249"
    }
    
    # Add authentication
    if API_KEY:
        print("\n🔑 Using API Key authentication")
        headers["Authorization"] = f"Bearer {API_KEY}"
        headers["X-API-Key"] = API_KEY
        params["api_key"] = API_KEY
    
    if USERNAME and PASSWORD:
        print("🔑 Using Basic authentication")
        auth = (USERNAME, PASSWORD)
    
    try:
        print(f"\n📡 Sending request to: {API_URL}")
        print(f"   IMEI: {params['imei']}")
        print(f"   Date Range: {params['start_date']} to {params['end_date']}")
        
        response = requests.get(
            API_URL,
            params=params,
            headers=headers if headers else None,
            auth=auth,
            timeout=30
        )
        
        print(f"\n📊 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            print("\n" + "="*70)
            print("✅ SUCCESS! API authentication is working correctly!")
            print("="*70)
            
            try:
                data = response.json()
                print(f"\n📦 Response Data Type: {type(data)}")
                if isinstance(data, list):
                    print(f"   Number of records: {len(data)}")
                    if data:
                        print(f"   Sample record keys: {list(data[0].keys()) if data else 'N/A'}")
                elif isinstance(data, dict):
                    print(f"   Response keys: {list(data.keys())}")
                
                # Show first 200 chars of response
                response_preview = str(data)[:200]
                print(f"\n📄 Response Preview:\n   {response_preview}...")
                
            except Exception as e:
                print(f"\n📄 Raw Response (first 200 chars):\n   {response.text[:200]}")
        
        elif response.status_code == 401:
            print("\n" + "="*70)
            print("❌ AUTHENTICATION FAILED! (401 Unauthorized)")
            print("="*70)
            print("\n🔍 Possible causes:")
            print("   1. Invalid API key")
            print("   2. Incorrect username/password")
            print("   3. API key expired")
            print("   4. IP address not whitelisted")
            print("\n📞 Action Required:")
            print("   Contact HealthAssist support to verify your credentials")
            print("   or request new API access.")
            print("="*70)
        
        elif response.status_code == 403:
            print("\n" + "="*70)
            print("❌ FORBIDDEN! (403)")
            print("="*70)
            print("\nYour credentials are valid but you don't have permission.")
            print("Contact HealthAssist support to check your API access level.")
        
        elif response.status_code == 404:
            print("\n" + "="*70)
            print("❌ API ENDPOINT NOT FOUND! (404)")
            print("="*70)
            print("\nThe API URL might be incorrect.")
            print("Check with HealthAssist support for the correct endpoint.")
        
        else:
            print("\n" + "="*70)
            print(f"⚠️  Unexpected Status Code: {response.status_code}")
            print("="*70)
            print(f"\n📄 Response:\n{response.text[:500]}")
        
    except requests.exceptions.Timeout:
        print("\n❌ ERROR: Request timed out after 30 seconds")
        print("   Check your internet connection or try again later.")
    
    except requests.exceptions.ConnectionError as e:
        print("\n❌ ERROR: Connection failed")
        print(f"   {str(e)}")
        print("   Check your internet connection.")
    
    except Exception as e:
        print(f"\n❌ Unexpected Error: {type(e).__name__}")
        print(f"   {str(e)}")
    
    print("\n" + "="*70)
    print("Test completed!")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
