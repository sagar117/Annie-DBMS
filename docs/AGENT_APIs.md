# Agent & Agent-Organization Mapping APIs Documentation

## Base URL
```
http://localhost:5000
```

---

## Agent APIs

### 1. Get All Agents
Retrieve all agents in the system.

**Endpoint:** `GET /api/agents`

**Response:** `200 OK`
```json
[
  {
    "id": 1,
    "agent_name": "annie_RPM",
    "program_name": "RPM",
    "prompt_path": "prompts/annie_RPM.txt"
  },
  {
    "id": 2,
    "agent_name": "annie_HMES",
    "program_name": "Health Monitoring",
    "prompt_path": "prompts/annie_HMES.txt"
  }
]
```

**cURL Example:**
```bash
curl -X GET "http://localhost:5000/api/agents"
```

---

### 2. Create Agent
Create a new agent in the system.

**Endpoint:** `POST /api/agents`

**Request Headers:**
```
Content-Type: application/json
```

**Request Body:**
```json
{
  "agent_name": "annie_RPM",
  "program_name": "RPM",
  "prompt_path": "prompts/annie_RPM.txt"
}
```

**Response:** `200 OK`
```json
{
  "id": 1,
  "agent_name": "annie_RPM",
  "program_name": "RPM",
  "prompt_path": "prompts/annie_RPM.txt"
}
```

**cURL Example:**
```bash
curl -X POST "http://localhost:5000/api/agents" \
  -H "Content-Type: application/json" \
  -d '{
    "agent_name": "annie_RPM",
    "program_name": "RPM",
    "prompt_path": "prompts/annie_RPM.txt"
  }'
```

---

### 3. Get Agent by ID
Retrieve a specific agent by their ID.

**Endpoint:** `GET /api/agents/{agent_id}`

**Path Parameters:**
- `agent_id` (integer, required) - The ID of the agent

**Response:** `200 OK`
```json
{
  "id": 1,
  "agent_name": "annie_RPM",
  "program_name": "RPM",
  "prompt_path": "prompts/annie_RPM.txt"
}
```

**Error Response:** `404 Not Found`
```json
{
  "detail": "Agent not found"
}
```

**cURL Example:**
```bash
curl -X GET "http://localhost:5000/api/agents/1"
```

---

### 4. Update Agent
Update an existing agent's information.

**Endpoint:** `PUT /api/agents/{agent_id}`

**Path Parameters:**
- `agent_id` (integer, required) - The ID of the agent

**Request Headers:**
```
Content-Type: application/json
```

**Request Body:**
```json
{
  "program_name": "RPM Updated",
  "prompt_path": "prompts/annie_RPM_v2.txt"
}
```

**Response:** `200 OK`
```json
{
  "id": 1,
  "agent_name": "annie_RPM",
  "program_name": "RPM Updated",
  "prompt_path": "prompts/annie_RPM_v2.txt"
}
```

**Error Response:** `404 Not Found`
```json
{
  "detail": "Agent not found"
}
```

**cURL Example:**
```bash
curl -X PUT "http://localhost:5000/api/agents/1" \
  -H "Content-Type: application/json" \
  -d '{
    "program_name": "RPM Updated",
    "prompt_path": "prompts/annie_RPM_v2.txt"
  }'
```

---

### 5. Delete Agent
Delete an agent from the system.

**Endpoint:** `DELETE /api/agents/{agent_id}`

**Path Parameters:**
- `agent_id` (integer, required) - The ID of the agent

**Response:** `200 OK`
```json
{
  "message": "Agent deleted successfully"
}
```

**Error Response:** `404 Not Found`
```json
{
  "detail": "Agent not found"
}
```

**cURL Example:**
```bash
curl -X DELETE "http://localhost:5000/api/agents/1"
```

---

## Agent-Organization Mapping APIs

### 1. Get All Mappings
Retrieve all agent-organization mappings.

**Endpoint:** `GET /api/agent-org-mapping/`

**Response:** `200 OK`
```json
[
  {
    "id": 1,
    "agent_id": 1,
    "org_id": 5,
    "is_visible": true
  },
  {
    "id": 2,
    "agent_id": 2,
    "org_id": 5,
    "is_visible": false
  }
]
```

**cURL Example:**
```bash
curl -X GET "http://localhost:5000/api/agent-org-mapping/"
```

---

### 2. Get Mappings by Organization ID
Retrieve all agent-organization mappings for a specific organization.

**Endpoint:** `GET /api/agent-org-mapping/org/{org_id}`

**Path Parameters:**
- `org_id` (integer, required) - The ID of the organization

**Response:** `200 OK`
```json
[
  {
    "id": 1,
    "agent_id": 1,
    "org_id": 5,
    "is_visible": true
  },
  {
    "id": 2,
    "agent_id": 2,
    "org_id": 5,
    "is_visible": false
  }
]
```

**cURL Example:**
```bash
curl -X GET "http://localhost:5000/api/agent-org-mapping/org/5"
```

---

### 3. Create Mapping
Create a new agent-organization mapping.

**Endpoint:** `POST /api/agent-org-mapping/`

**Request Headers:**
```
Content-Type: application/json
```

**Request Body:**
```json
{
  "agent_id": 1,
  "org_id": 5,
  "is_visible": true
}
```

**Response:** `200 OK`
```json
{
  "id": 1,
  "agent_id": 1,
  "org_id": 5,
  "is_visible": true
}
```

**cURL Example:**
```bash
curl -X POST "http://localhost:5000/api/agent-org-mapping/" \
  -H "Content-Type: application/json" \
  -d '{
    "agent_id": 1,
    "org_id": 5,
    "is_visible": true
  }'
```

---

### 4. Update Mapping
Update an existing agent-organization mapping.

**Endpoint:** `PUT /api/agent-org-mapping/{mapping_id}`

**Path Parameters:**
- `mapping_id` (integer, required) - The ID of the mapping

**Request Headers:**
```
Content-Type: application/json
```

**Request Body:**
```json
{
  "is_visible": false
}
```

**Response:** `200 OK`
```json
{
  "id": 1,
  "agent_id": 1,
  "org_id": 5,
  "is_visible": false
}
```

**Error Response:** `404 Not Found`
```json
{
  "detail": "Mapping not found"
}
```

**cURL Example:**
```bash
curl -X PUT "http://localhost:5000/api/agent-org-mapping/1" \
  -H "Content-Type: application/json" \
  -d '{
    "is_visible": false
  }'
```

---

### 5. Delete Mapping
Delete an agent-organization mapping.

**Endpoint:** `DELETE /api/agent-org-mapping/{mapping_id}`

**Path Parameters:**
- `mapping_id` (integer, required) - The ID of the mapping

**Response:** `200 OK`
```json
{
  "detail": "Mapping deleted successfully"
}
```

**Error Response:** `404 Not Found`
```json
{
  "detail": "Mapping not found"
}
```

**cURL Example:**
```bash
curl -X DELETE "http://localhost:5000/api/agent-org-mapping/1"
```

---

## Data Models

### Agent
```json
{
  "id": "integer",
  "agent_name": "string",
  "program_name": "string",
  "prompt_path": "string"
}
```

### Agent-Organization Mapping
```json
{
  "id": "integer",
  "agent_id": "integer",
  "org_id": "integer",
  "is_visible": "boolean"
}
```

---

## Common Error Responses

### 404 Not Found
```json
{
  "detail": "Resource not found"
}
```

### 422 Validation Error
```json
{
  "detail": [
    {
      "loc": ["body", "field_name"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

---

## Notes

1. All endpoints require the FastAPI server to be running on `http://localhost:5000`
2. The `is_visible` field in Agent-Organization Mapping controls whether an agent is visible to a specific organization
3. Foreign key constraints ensure data integrity between agents, organizations, and mappings
4. Agent names should match the prompt file names in the `prompts/` directory
