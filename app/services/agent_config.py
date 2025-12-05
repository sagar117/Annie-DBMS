# agent_config.py

AGENT_CONFIG = {
    "annie_new_HMES": {
        "dynamic_handler": "specific_handler_for_HMES",
        "hmes_context": True,
        "temperature": 0.4,
        "prompt": "You are a helpful AI nurse assisting a patient with HMES readings.",
        "personalized_greeting": False,
        "first_speak": False,
        "send_sms_after_call": False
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
        "first_speak": False,
        "send_sms_after_call": False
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