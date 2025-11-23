-- SQL Script to Create Agent and Agent-Organization Mapping Tables

-- Create agents table
CREATE TABLE IF NOT EXISTS agents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_name VARCHAR NOT NULL,
    prompt_path VARCHAR NOT NULL,
    program_name VARCHAR NOT NULL
);

-- Create agent_org_mapping table
CREATE TABLE IF NOT EXISTS agent_org_mapping (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id INTEGER NOT NULL,
    org_id INTEGER NOT NULL,
    is_visible BOOLEAN DEFAULT 1,
    FOREIGN KEY (agent_id) REFERENCES agents(id),
    FOREIGN KEY (org_id) REFERENCES organizations(id)
);

-- Create index on org_id for faster lookups
CREATE INDEX IF NOT EXISTS idx_agent_org_mapping_org_id ON agent_org_mapping(org_id);

-- Insert predefined agents
INSERT INTO agents (agent_name, program_name, prompt_path) VALUES
    ('annie_RPM', 'RPM', 'prompts/annie_RPM.txt'),
    ('annie_HMES', 'Health Monitoring', 'prompts/annie_HMES.txt'),
    ('annie_new_HMES', 'New Health Monitoring', 'prompts/annie_new_HMES.txt'),
    ('annie_RPM_followup', 'RPM Callback', 'prompts/annie_RPM_followup.txt'),
    ('wellcare_marketing', 'Marketing Agent*', 'prompts/wellcare_marketing.txt'),
    ('annie_survey', 'Survey', 'prompts/annie_survey.txt');

-- Verify the data
SELECT * FROM agents;
SELECT * FROM agent_org_mapping;
