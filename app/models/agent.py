from sqlalchemy import Column, Integer, String
from app.db import Base

class Agent(Base):
    __tablename__ = "agents"

    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String, nullable=False)  # Renamed from display_name to agent_name
    prompt_path = Column(String, nullable=False)
    program_name = Column(String, nullable=False)  # Added program_name column

# Predefined agent-program mappings
AGENT_PROGRAM_MAPPINGS = [
    {"agent_name": "annie_RPM", "program_name": "RPM"},
    {"agent_name": "annie_HMES", "program_name": "Health Monitoring"},
    {"agent_name": "annie_new_HMES", "program_name": "New Health Monitoring"},
    {"agent_name": "annie_RPM_followup", "program_name": "RPM Callback"},
    {"agent_name": "wellcare_marketing", "program_name": "Marketing Agent*"},
    {"agent_name": "annie_survey", "program_name": "Survey"},
]