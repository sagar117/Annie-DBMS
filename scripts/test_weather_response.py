#!/usr/bin/env python
"""
Test script to verify weather API response format
"""

import sys
import os
import json
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.services.deepgram_handler import get_weather_data

print("Testing Weather API Response Format")
print("=" * 60)

# Test the weather API
location = "Bangalore"
print(f"\n1. Calling get_weather_data('{location}')...")
weather = get_weather_data(location)

print(f"\n2. Raw Response:")
print(json.dumps(weather, indent=2))

print(f"\n3. What would be sent to Deepgram:")
# Simulate what handle_function_call returns
if weather.get("success"):
    response = {
        "success": True,
        "location": weather.get("location"),
        "temperature": f"{weather.get('temperature_f')}°F (feels like {weather.get('feels_like_f')}°F)",
        "condition": weather.get("condition"),
        "humidity": f"{weather.get('humidity')}%",
        "wind": f"{weather.get('wind_mph')} mph",
        "message": f"The weather in {weather.get('location')} is currently {weather.get('condition')} with a temperature of {weather.get('temperature_f')} degrees Fahrenheit."
    }
else:
    response = weather

print(json.dumps(response, indent=2))

print(f"\n4. FunctionCallResponse that would be sent:")
function_response = {
    "type": "FunctionCallResponse",
    "function_call_id": "call_test_12345",
    "output": response
}
print(json.dumps(function_response, indent=2))

print("\n" + "=" * 60)
print("✅ Test complete - check if JSON is valid")
print("=" * 60)
