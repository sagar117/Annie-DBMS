#!/usr/bin/env python3
"""
Test script for HealthAssist Sync API
"""

import requests
import json

# Configuration
BASE_URL = "http://localhost:5000"
SYNC_ENDPOINT = f"{BASE_URL}/api/hmes_readings/sync-healthassist"

def test_sync_by_patient_id(patient_id: int):
    """Test sync using patient_id"""
    print(f"\n{'='*60}")
    print(f"Testing sync for patient_id: {patient_id}")
    print(f"{'='*60}")
    
    payload = {"patient_id": patient_id}
    
    try:
        response = requests.post(SYNC_ENDPOINT, json=payload, timeout=60)
        print(f"\nStatus Code: {response.status_code}")
        print(f"\nResponse:")
        print(json.dumps(response.json(), indent=2))
        
        if response.status_code == 200:
            data = response.json()
            print(f"\n✅ Success!")
            print(f"   Status: {data['status']}")
            print(f"   New readings: {data['new_readings_count']}")
            print(f"   Updated readings: {data['updated_readings_count']}")
            print(f"   Skipped readings: {data['skipped_readings_count']}")
            print(f"   Synced dates: {len(data['synced_dates'])}")
        else:
            print(f"\n❌ Error: {response.json().get('detail', 'Unknown error')}")
            
    except requests.exceptions.Timeout:
        print("\n❌ Request timed out")
    except requests.exceptions.RequestException as e:
        print(f"\n❌ Request failed: {e}")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")


def test_sync_by_imei(imei_number: int):
    """Test sync using imei_number"""
    print(f"\n{'='*60}")
    print(f"Testing sync for IMEI: {imei_number}")
    print(f"{'='*60}")
    
    payload = {"imei_number": imei_number}
    
    try:
        response = requests.post(SYNC_ENDPOINT, json=payload, timeout=60)
        print(f"\nStatus Code: {response.status_code}")
        print(f"\nResponse:")
        print(json.dumps(response.json(), indent=2))
        
        if response.status_code == 200:
            data = response.json()
            print(f"\n✅ Success!")
            print(f"   Status: {data['status']}")
            print(f"   New readings: {data['new_readings_count']}")
            print(f"   Updated readings: {data['updated_readings_count']}")
            print(f"   Skipped readings: {data['skipped_readings_count']}")
            print(f"   Synced dates: {len(data['synced_dates'])}")
        else:
            print(f"\n❌ Error: {response.json().get('detail', 'Unknown error')}")
            
    except requests.exceptions.Timeout:
        print("\n❌ Request timed out")
    except requests.exceptions.RequestException as e:
        print(f"\n❌ Request failed: {e}")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")


def test_error_cases():
    """Test error handling"""
    print(f"\n{'='*60}")
    print(f"Testing Error Cases")
    print(f"{'='*60}")
    
    # Test 1: No patient_id or imei_number
    print("\n1. Testing with no identifiers...")
    response = requests.post(SYNC_ENDPOINT, json={})
    print(f"   Status: {response.status_code}")
    print(f"   Error: {response.json().get('detail')}")
    
    # Test 2: Invalid patient_id
    print("\n2. Testing with invalid patient_id...")
    response = requests.post(SYNC_ENDPOINT, json={"patient_id": 999999})
    print(f"   Status: {response.status_code}")
    print(f"   Error: {response.json().get('detail')}")
    
    # Test 3: Invalid imei_number
    print("\n3. Testing with invalid imei_number...")
    response = requests.post(SYNC_ENDPOINT, json={"imei_number": 999999999})
    print(f"   Status: {response.status_code}")
    print(f"   Error: {response.json().get('detail')}")


if __name__ == "__main__":
    print("HealthAssist Sync API Test Script")
    print("="*60)
    
    # Get patient info from user
    print("\nChoose test option:")
    print("1. Test by patient_id")
    print("2. Test by IMEI number")
    print("3. Test error cases")
    print("4. Run all tests")
    
    choice = input("\nEnter choice (1-4): ").strip()
    
    if choice == "1":
        patient_id = int(input("Enter patient_id: "))
        test_sync_by_patient_id(patient_id)
    
    elif choice == "2":
        imei = int(input("Enter IMEI number: "))
        test_sync_by_imei(imei)
    
    elif choice == "3":
        test_error_cases()
    
    elif choice == "4":
        # Run all tests with sample data
        print("\nRunning all tests...")
        patient_id = int(input("Enter a valid patient_id for testing: "))
        test_sync_by_patient_id(patient_id)
        test_error_cases()
    
    else:
        print("Invalid choice!")
    
    print(f"\n{'='*60}")
    print("Test completed!")
    print(f"{'='*60}\n")
