# agent_config.py

AGENT_CONFIG = {
    "annie_new_HMES": {
        "dynamic_handler": "specific_handler_for_HMES",
        "hmes_context": True,
        "temperature": 0.4,
        "prompt": "You are a helpful AI nurse assisting a patient with HMES readings.",
        "personalized_greeting": False,
        "first_speak": True,
        "send_sms_after_call": False,
        "functions": [
            {
                "name": "get_weather",
                "description": "Get current weather information for a specific location. Use this when the patient asks about weather, temperature, or outdoor conditions.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "location": {
                            "type": "string",
                            "description": "City name, state, or zip code (e.g., 'New York', 'Miami, FL', '10001')"
                        }
                    },
                    "required": ["location"]
                }
            },
            {
                "name": "get_horoscope",
                "description": "Get daily horoscope for a zodiac sign. Use this when the patient asks about their horoscope or daily zodiac reading.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "sign": {
                            "type": "string",
                            "description": "Zodiac sign (aries, taurus, gemini, cancer, leo, virgo, libra, scorpio, sagittarius, capricorn, aquarius, pisces)",
                            "enum": ["aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces"]
                        }
                    },
                    "required": ["sign"]
                }
            }
        ]
    },
    "wellcare_marketing": {
        "dynamic_handler": "marketing_handler",
        "hmes_context": False,
        "temperature": 0.4,
        "prompt": "You are a marketing assistant providing follow-up information.",
        "personalized_greeting": True,
        "first_speak": True,
        "send_sms_after_call": False
    },
    "annie_RPM": {
        "dynamic_handler": "default_handler",
        "hmes_context": False,
        "temperature": 0.4,
        "prompt": "You are a helpful AI nurse assisting a patient with RPM.",
        "personalized_greeting": False,
        "first_speak": True,
        "send_sms_after_call": False,
        "functions": [
            {
                "name": "get_weather",
                "description": "Get current weather information for a specific location. Use this when the patient asks about weather, temperature, or outdoor conditions.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "location": {
                            "type": "string",
                            "description": "City name, state, or zip code (e.g., 'New York', 'Miami, FL', '10001')"
                        }
                    },
                    "required": ["location"]
                }
            },
            {
                "name": "get_horoscope",
                "description": "Get daily horoscope for a zodiac sign. Use this when the patient asks about their horoscope or daily zodiac reading.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "sign": {
                            "type": "string",
                            "description": "Zodiac sign (aries, taurus, gemini, cancer, leo, virgo, libra, scorpio, sagittarius, capricorn, aquarius, pisces)",
                            "enum": ["aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces"]
                        }
                    },
                    "required": ["sign"]
                }
            }
        ]
    },
    "loantap_emi": {
        "personalized_greeting": False,
        "first_speak": True,
        "send_sms_after_call": False,
    },
        "annie_survey": {
        "dynamic_handler": "default_handler",
        "hmes_context": False,
        "temperature": 0.4,
        "prompt": "You are a helpful AI nurse assisting a patient with RPM.",
        "personalized_greeting": True,
        "first_speak": True,
        "send_sms_after_call": False
    },
    "annie_weather": {
        "dynamic_handler": "default_handler",
        "hmes_context": False,
        "temperature": 0.4,
        "prompt": "You are a helpful AI nurse assisting a patient.",
        "personalized_greeting": False,
        "first_speak": False,
        "send_sms_after_call": False,
        "functions": [
            {
                "name": "get_weather",
                "description": "Get current weather information for a specific location. Use this when the patient asks about weather, temperature, or outdoor conditions.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "location": {
                            "type": "string",
                            "description": "City name, state, or zip code (e.g., 'New York', 'Miami, FL', '10001')"
                        }
                    },
                    "required": ["location"]
                }
            }
        ]
    },
    "annie_horoscope": {
        "dynamic_handler": "default_handler",
        "hmes_context": False,
        "temperature": 0.4,
        "prompt": "You are a helpful AI nurse assisting a patient.",
        "personalized_greeting": False,
        "first_speak": False,
        "send_sms_after_call": False,
        "functions": [
            {
                "name": "get_horoscope",
                "description": "Get daily horoscope for a zodiac sign. Use this when the patient asks about their horoscope or daily zodiac reading.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "sign": {
                            "type": "string",
                            "description": "Zodiac sign (aries, taurus, gemini, cancer, leo, virgo, libra, scorpio, sagittarius, capricorn, aquarius, pisces)",
                            "enum": ["aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces"]
                        }
                    },
                    "required": ["sign"]
                }
            }
        ]
    },
    "default": {
        "dynamic_handler": "default_handler",
        "hmes_context": False,
        "temperature": 0.4,
        "prompt": "You are a helpful AI nurse assisting a patient.",
        "personalized_greeting": False,
        "first_speak": False,
        "send_sms_after_call": False
    },
}
