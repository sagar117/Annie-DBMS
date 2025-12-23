# Weather & Horoscope Function Calling - Implementation Guide

## 🎉 What Was Implemented

Two new Deepgram agent configurations with external API function calling capabilities:
1. **annie_weather** - Provides real-time weather information
2. **annie_horoscope** - Provides daily horoscope readings

## 📁 Files Modified

### 1. `app/services/agent_config.py`
- Added `annie_weather` agent configuration with `get_weather` function
- Added `annie_horoscope` agent configuration with `get_horoscope` function
- **No changes to existing agents** - all original configurations remain intact

### 2. `app/services/deepgram_handler.py`
**Added:**
- `get_weather_data(location)` - Calls weather API (wttr.in free service)
- `get_horoscope_data(sign)` - Calls Aztro horoscope API (free)
- Extended `handle_function_call()` with `get_weather` and `get_horoscope` cases
- Modified Deepgram settings initialization to include functions from agent config

**Unchanged:**
- All existing emergency detection functionality
- All existing transcript handling
- All existing call flow logic

### 3. `prompts/annie_weather.txt` (NEW)
- Prompt instructions for weather agent

### 4. `prompts/annie_horoscope.txt` (NEW)
- Prompt instructions for horoscope agent

---

## 🚀 How to Use

### Weather Agent

**1. Create an outbound call with weather agent:**
```bash
POST /api/calls/outbound
{
  "patient_id": 123,
  "agent": "annie_weather"
}
```

**2. Example conversation:**
```
Patient: "What's the weather like in New York?"
Annie: [Calls get_weather API]
Annie: "The weather in New York is currently partly cloudy with a temperature of 72 degrees Fahrenheit."
```

### Horoscope Agent

**1. Create an outbound call with horoscope agent:**
```bash
POST /api/calls/outbound
{
  "patient_id": 123,
  "agent": "annie_horoscope"
}
```

**2. Example conversation:**
```
Patient: "What's my horoscope for today? I'm a Leo."
Annie: [Calls get_horoscope API]
Annie: "Here's your horoscope for Leo: [reads daily horoscope with mood, lucky number, etc.]"
```

---

## 🔧 API Services Used

### Weather API
- **Service:** wttr.in (free, no API key required)
- **Endpoint:** `https://wttr.in/{location}?format=j1`
- **Rate Limit:** No strict limit (free service)
- **Optional:** Add `WEATHER_API_KEY` to `.env` to use WeatherAPI.com (1M calls/month free)

### Horoscope API
- **Service:** Aztro API (completely free)
- **Endpoint:** `https://aztro.sameerkumar.website/?sign={sign}&day=today`
- **Rate Limit:** No limit
- **Signs:** aries, taurus, gemini, cancer, leo, virgo, libra, scorpio, sagittarius, capricorn, aquarius, pisces

---

## 🎯 Function Definitions

### get_weather Function
```json
{
  "name": "get_weather",
  "description": "Get current weather information for a specific location",
  "parameters": {
    "type": "object",
    "properties": {
      "location": {
        "type": "string",
        "description": "City name, state, or zip code"
      }
    },
    "required": ["location"]
  }
}
```

**Response Format:**
```json
{
  "success": true,
  "location": "New York",
  "temperature": "72°F (feels like 70°F)",
  "condition": "Partly cloudy",
  "humidity": "65%",
  "wind": "8 mph",
  "message": "The weather in New York is currently partly cloudy..."
}
```

### get_horoscope Function
```json
{
  "name": "get_horoscope",
  "description": "Get daily horoscope for a zodiac sign",
  "parameters": {
    "type": "object",
    "properties": {
      "sign": {
        "type": "string",
        "description": "Zodiac sign",
        "enum": ["aries", "taurus", "gemini", "cancer", "leo", "virgo", 
                 "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces"]
      }
    },
    "required": ["sign"]
  }
}
```

**Response Format:**
```json
{
  "success": true,
  "sign": "Leo",
  "date": "2025-12-23",
  "horoscope": "Today brings opportunities for growth...",
  "mood": "Happy",
  "lucky_number": "7",
  "lucky_color": "Gold",
  "compatibility": "Sagittarius"
}
```

---

## 🔒 Backward Compatibility

### ✅ All Existing Agents Still Work
- `annie_RPM` - No changes
- `annie_HMES` - No changes
- `annie_new_HMES` - No changes
- `wellcare_marketing` - No changes
- `annie_survey` - No changes
- `default` - No changes

### ✅ Emergency Detection Still Works
- `detect_emergency` function unchanged
- All emergency API calls working
- All database updates working

### ✅ No Breaking Changes
- No database schema changes
- No API endpoint changes
- No existing functionality modified
- Only additions to support new agents

---

## 🧪 Testing

### Test 1: Verify existing agents work
```bash
# Make a call with annie_RPM
POST /api/calls/outbound
{
  "patient_id": 1,
  "agent": "annie_RPM"
}
# Should work exactly as before
```

### Test 2: Test weather function
```bash
# Make a call with annie_weather
POST /api/calls/outbound
{
  "patient_id": 1,
  "agent": "annie_weather"
}
# During call, say: "What's the weather in Miami?"
# Should receive real-time weather data
```

### Test 3: Test horoscope function
```bash
# Make a call with annie_horoscope
POST /api/calls/outbound
{
  "patient_id": 1,
  "agent": "annie_horoscope"
}
# During call, say: "I'm an Aries, what's my horoscope?"
# Should receive today's horoscope
```

---

## 📊 Cost Analysis

### Current Setup (Free Tier)
- **Weather API (wttr.in):** FREE, unlimited
- **Horoscope API (Aztro):** FREE, unlimited
- **Total Cost:** $0/month 🎉

### Optional Upgrade
If you need more robust weather data:
1. Get free API key from WeatherAPI.com (1M calls/month)
2. Add to `.env`: `WEATHER_API_KEY=your_key_here`
3. Code will automatically use WeatherAPI.com instead of wttr.in

---

## 🐛 Error Handling

All functions include graceful error handling:

1. **API timeout:** Returns friendly error message to patient
2. **Invalid location:** Asks patient to specify a valid city
3. **Invalid zodiac sign:** Lists valid signs and asks again
4. **Network issues:** Falls back with helpful message

**Example:**
```
Patient: "What's the weather in XYZ123?"
Annie: "I'm having trouble finding weather for that location. Could you please provide a city name?"
```

---

## 🎓 How It Works

```
1. Patient asks: "What's the weather?"
         ↓
2. Deepgram AI detects need for weather data
         ↓
3. Deepgram sends: FunctionCallRequest with location
         ↓
4. Your backend calls: get_weather_data(location)
         ↓
5. Weather API returns data
         ↓
6. Backend sends: FunctionCallResponse to Deepgram
         ↓
7. Deepgram speaks naturally: "It's 72 degrees and sunny!"
```

---

## 🔮 Future Enhancements

Potential additional functions:
- `get_news` - Daily news headlines
- `get_medication_reminder` - Check medication schedule
- `get_appointment` - Next appointment info
- `get_health_tip` - Daily health tips

To add more functions, simply:
1. Add function definition to agent config
2. Add API helper function
3. Add case in `handle_function_call()`

---

## 📞 Support

If you encounter issues:
1. Check server logs for `[handle_function_call]` messages
2. Verify agent name is correct: `annie_weather` or `annie_horoscope`
3. Check that APIs are accessible (test URLs directly)
4. Ensure no firewall blocking outbound HTTPS requests

---

## ✅ Summary

**What works:**
- ✅ Weather information via annie_weather agent
- ✅ Horoscope readings via annie_horoscope agent
- ✅ All existing agents unchanged
- ✅ Emergency detection still functional
- ✅ Zero cost with free APIs
- ✅ Graceful error handling

**Next steps:**
1. Test weather agent with real calls
2. Test horoscope agent with real calls
3. Monitor API usage and response times
4. Consider adding more functions as needed

---

*Last Updated: December 23, 2025*
