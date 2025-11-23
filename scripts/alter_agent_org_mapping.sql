-- SQL Script to alter existing agent_org_mapping table to use agent_id instead of agent_name

-- Step 1: Create a new table with the correct schema
CREATE TABLE IF NOT EXISTS agent_org_mapping_new (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id INTEGER NOT NULL,
    org_id INTEGER NOT NULL,
    is_visible BOOLEAN DEFAULT 1,
    FOREIGN KEY (agent_id) REFERENCES agents(id),
    FOREIGN KEY (org_id) REFERENCES organizations(id)
);

-- Step 2: Copy data from old table to new table (if you have existing data)
-- This assumes you have a way to map agent_name to agent_id
-- INSERT INTO agent_org_mapping_new (id, agent_id, org_id, is_visible)
-- SELECT aom.id, a.id, aom.org_id, aom.is_visible
-- FROM agent_org_mapping aom
-- JOIN agents a ON aom.agent_name = a.agent_name;

-- Step 3: Drop the old table
DROP TABLE IF EXISTS agent_org_mapping;

-- Step 4: Rename the new table
ALTER TABLE agent_org_mapping_new RENAME TO agent_org_mapping;

-- Step 5: Create index on org_id and agent_id for faster lookups
CREATE INDEX IF NOT EXISTS idx_agent_org_mapping_org_id ON agent_org_mapping(org_id);
CREATE INDEX IF NOT EXISTS idx_agent_org_mapping_agent_id ON agent_org_mapping(agent_id);

-- Verify the changes
SELECT * FROM agent_org_mapping;
