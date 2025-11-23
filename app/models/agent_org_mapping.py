from sqlalchemy import Column, Integer, String, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.db import Base

class AgentOrgMapping(Base):
    __tablename__ = "agent_org_mapping"

    id = Column(Integer, primary_key=True, index=True)
    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=False)
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    is_visible = Column(Boolean, default=True)  # Toggle visibility for the agent

    # Relationships
    agent = relationship("Agent", back_populates="org_mappings")
    organization = relationship("Organization", back_populates="agent_mappings")

class Organization(Base):
    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)

    # Relationships
    agent_mappings = relationship("AgentOrgMapping", back_populates="organization")