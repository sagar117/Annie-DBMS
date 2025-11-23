from app.db import Base, engine
from app.models.agent import Agent
from app.models.agent_org_mapping import AgentOrgMapping

# Create all tables
if __name__ == "__main__":
    print("Creating tables...")
    Base.metadata.create_all(bind=engine)
    print("Tables created successfully.")