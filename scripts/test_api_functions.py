#!/usr/bin/env python
"""
Quick test script to verify weather and horoscope API functions work.
Run this to test before making actual calls.
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.services.deepgram_handler import get_weather_data, get_horoscope_data

print("=" * 60)
print("Testing Weather & Horoscope API Functions")
print("=" * 60)

# Test 1: Weather API
print("\n[TEST 1] Fetching weather for New York...")
weather = get_weather_data("New York")
print(f"Success: {weather.get('success')}")
if weather.get('success'):
    print(f"Location: {weather.get('location')}")
    print(f"Temperature: {weather.get('temperature_f')}°F")
    print(f"Condition: {weather.get('condition')}")
    print(f"Humidity: {weather.get('humidity')}%")
else:
    print(f"Error: {weather.get('error')}")

# Test 2: Horoscope API
print("\n[TEST 2] Fetching horoscope for Leo...")
horoscope = get_horoscope_data("leo")
print(f"Success: {horoscope.get('success')}")
if horoscope.get('success'):
    print(f"Sign: {horoscope.get('sign')}")
    print(f"Date: {horoscope.get('date')}")
    print(f"Horoscope: {horoscope.get('description')[:100]}...")
    print(f"Mood: {horoscope.get('mood')}")
    print(f"Lucky Number: {horoscope.get('lucky_number')}")
else:
    print(f"Error: {horoscope.get('error')}")

# Test 3: Invalid inputs
print("\n[TEST 3] Testing error handling...")
weather_invalid = get_weather_data("")
print(f"Empty location handled: {not weather_invalid.get('success')}")

horoscope_invalid = get_horoscope_data("invalid_sign")
print(f"Invalid sign handled: {not horoscope_invalid.get('success')}")

print("\n" + "=" * 60)
print("✅ All tests completed!")
print("=" * 60)
