# ToDo API Documentation

## Base URL
```
https://app.carify.health
```

---

## Overview

The ToDo API provides endpoints to manage tasks with features like task name, details, type, priority, due dates, deadlines, reminders, and actions. The API uses a separate database (`todo.db`) from the main application.

---

## Endpoints

### 1. Create Todo
Create a new todo task.

**Endpoint:** `POST /api/todo/`

**Request Headers:**
```
Content-Type: application/json
```

**Request Body:**
```json
{
  "userid": 1,
  "task_name": "Book flight to New York",
  "task_details": "Book round trip flight for vacation from Dec 20 to Dec 27, check for best prices",
  "task_type": "travel",
  "priority": "high",
  "duedate": "2025-12-15",
  "deadline": "2025-12-15T17:00:00",
  "reminder": true,
  "action": "pending",
  "isBookable": true,
  "bookingType": "flight",
  "bookingDetails": {
    "departure": {
      "airport": "JFK",
      "date": "2025-12-20",
      "time": "09:00"
    },
    "return": {
      "airport": "LGA",
      "date": "2025-12-27",
      "time": "18:00"
    },
    "airlines": ["Delta", "United"],
    "budget": {
      "min": 500,
      "max": 800,
      "currency": "USD"
    },
    "preferences": {
      "seatType": "window",
      "mealPreference": "vegetarian"
    }
  }
}
```

**Field Descriptions:**
- `userid` (required) - User ID from Google SSO login (links task to user)
- `task_name` (required) - Name/title of the task
- `task_details` (optional) - Detailed description of the task
- `task_type` (optional) - Category/type of task (e.g., "travel", "shopping", "personal", "work", "meeting")
- `priority` (optional) - Priority level (e.g., "high", "medium", "low")
- `duedate` (optional) - Due date (YYYY-MM-DD format)
- `deadline` (optional) - Deadline with time (ISO datetime format)
- `reminder` (optional) - Boolean flag for reminder (default: false)
- `action` (optional) - Current action/status (e.g., "pending", "in_progress", "completed")
- `isBookable` (optional) - Boolean flag indicating if task is bookable (default: false)
- `bookingType` (optional) - Type of booking (e.g., "flight", "hotel", "restaurant", "appointment")
- `bookingDetails` (optional) - JSON object with structured booking information (departure/arrival info, preferences, budget, etc.)

**Response:** `200 OK`
```json
{
  "id": 1,
  "userid": 1,
  "task_name": "Book flight to New York",
  "task_details": "Book round trip flight for vacation from Dec 20 to Dec 27, check for best prices",
  "task_type": "travel",
  "priority": "high",
  "duedate": "2025-12-15",
  "deadline": "2025-12-15T17:00:00",
  "reminder": true,
  "action": "pending",
  "isBookable": true,
  "bookingType": "flight",
  "bookingDetails": {
    "departure": {
      "airport": "JFK",
      "date": "2025-12-20",
      "time": "09:00"
    },
    "return": {
      "airport": "LGA",
      "date": "2025-12-27",
      "time": "18:00"
    },
    "airlines": ["Delta", "United"],
    "budget": {
      "min": 500,
      "max": 800,
      "currency": "USD"
    }
  },
  "created_at": "2025-12-13T10:30:00",
  "updated_at": "2025-12-13T10:30:00"
}
```

**cURL Example:**
```bash
curl -X POST "http://localhost:5000/api/todo/" \
  -H "Content-Type: application/json" \
  -d '{
    "userid": 1,
    "task_name": "Book flight to New York",
    "task_details": "Book round trip flight for vacation",
    "task_type": "travel",
    "priority": "high",
    "duedate": "2025-12-15",
    "deadline": "2025-12-15T17:00:00",
    "reminder": true,
    "action": "pending",
    "isBookable": true,
    "bookingType": "flight",
    "bookingDetails": {
      "departure": {"airport": "JFK", "date": "2025-12-20"},
      "return": {"airport": "LGA", "date": "2025-12-27"},
      "airlines": ["Delta", "United"],
      "budget": {"min": 500, "max": 800}
    }
  }'
```

---

### 2. List Todos
Retrieve a list of all todo tasks with optional filters.

**Endpoint:** `GET /api/todo/`

**Query Parameters:**
- `userid` (optional) - **Filter by user ID to get only user's tasks (recommended for security)**
- `task_type` (optional) - Filter by task type
- `priority` (optional) - Filter by priority
- `reminder` (optional) - Filter by reminder status (true/false)
- `page` (optional, default: 1) - Page number for pagination
- `limit` (optional, default: 50) - Number of items per page (max: 500)

**Response:** `200 OK`
```json
[
  {
    "id": 1,
    "userid": 1,
    "task_name": "Book flight to New York",
    "task_details": "Book round trip flight for vacation",
    "task_type": "travel",
    "priority": "high",
    "duedate": "2025-12-15",
    "deadline": "2025-12-15T17:00:00",
    "reminder": true,
    "action": "pending",
    "isBookable": true,
    "bookingType": "flight",
    "bookingDetails": {
      "departure": {"airport": "JFK", "date": "2025-12-20"},
      "return": {"airport": "LGA", "date": "2025-12-27"},
      "airlines": ["Delta", "United"]
    },
    "created_at": "2025-12-13T10:30:00",
    "updated_at": "2025-12-13T10:30:00"
  },
  {
    "id": 2,
    "userid": 1,
    "task_name": "Buy groceries",
    "task_details": "Get milk, eggs, bread, vegetables, and fruits from supermarket",
    "task_type": "shopping",
    "priority": "medium",
    "duedate": "2025-12-14",
    "deadline": "2025-12-14T16:00:00",
    "reminder": false,
    "action": "pending",
    "isBookable": false,
    "bookingType": null,
    "bookingDetails": null,
    "created_at": "2025-12-13T11:00:00",
    "updated_at": "2025-12-13T11:00:00"
  }
]
```

**cURL Examples:**

Get all todos for a specific user (recommended):
```bash
curl -X GET "http://localhost:5000/api/todo/?userid=1"
```

Get all todos (all users):
```bash
curl -X GET "http://localhost:5000/api/todo/"
```

Filter by priority for a specific user:
```bash
curl -X GET "http://localhost:5000/api/todo/?userid=1&priority=high"
```

Filter by task type and reminder for a specific user:
```bash
curl -X GET "http://localhost:5000/api/todo/?userid=1&task_type=travel&reminder=true"
```

With pagination:
```bash
curl -X GET "http://localhost:5000/api/todo/?page=1&limit=20"
```

**Note:** Results are ordered by due date (soonest first), then by priority.

---

### 3. Get Todo by ID
Retrieve a specific todo task by its ID.

**Endpoint:** `GET /api/todo/{todo_id}`

**Path Parameters:**
- `todo_id` (integer, required) - The ID of the todo

**Query Parameters:**
- `userid` (optional) - **Filter by user ID to ensure user owns the task (recommended for security)**

**Response:** `200 OK`
```json
{
  "id": 1,
  "userid": 1,
  "task_name": "Book flight to New York",
  "task_details": "Book round trip flight for vacation",
  "task_type": "travel",
  "priority": "high",
  "duedate": "2025-12-15",
  "deadline": "2025-12-15T17:00:00",
  "reminder": true,
  "action": "pending",
  "isBookable": true,
  "bookingType": "flight",
  "bookingDetails": {
    "departure": {"airport": "JFK", "date": "2025-12-20"},
    "return": {"airport": "LGA", "date": "2025-12-27"}
  },
  "created_at": "2025-12-13T10:30:00",
  "updated_at": "2025-12-13T10:30:00"
}
```

**Error Response:** `404 Not Found`
```json
{
  "detail": "Todo not found"
}
```

**cURL Example:**
```bash
# Get todo and verify user owns it (recommended)
curl -X GET "http://localhost:5000/api/todo/1?userid=1"

# Get todo without user verification
curl -X GET "http://localhost:5000/api/todo/1"
```

---

### 4. Update Todo
Update an existing todo task. Only provide fields you want to update.

**Endpoint:** `PUT /api/todo/{todo_id}`

**Path Parameters:**
- `todo_id` (integer, required) - The ID of the todo

**Query Parameters:**
- `userid` (optional) - **Filter by user ID to ensure user owns the task (recommended for security)**

**Request Headers:**
```
Content-Type: application/json
```

**Request Body:**
All fields are optional. Only include fields you want to update.

```json
{
  "action": "completed",
  "reminder": false,
  "priority": "low"
}
```

**Response:** `200 OK`
```json
{
  "id": 1,
  "userid": 1,
  "task_name": "Book flight to New York",
  "task_details": "Book round trip flight for vacation",
  "task_type": "travel",
  "priority": "low",
  "duedate": "2025-12-15",
  "deadline": "2025-12-15T17:00:00",
  "reminder": false,
  "action": "completed",
  "isBookable": true,
  "bookingType": "flight",
  "bookingDetails": {
    "confirmationNumber": "ABC123XYZ",
    "departure": {"airport": "JFK", "date": "2025-12-20"},
    "return": {"airport": "LGA", "date": "2025-12-27"}
  },
  "created_at": "2025-12-13T10:30:00",
  "updated_at": "2025-12-13T15:45:00"
}
```

**Error Response:** `404 Not Found`
```json
{
  "detail": "Todo not found"
}
```

**cURL Examples:**

Mark as completed (with user verification):
```bash
curl -X PUT "http://localhost:5000/api/todo/1?userid=1" \
  -H "Content-Type: application/json" \
  -d '{"action": "completed"}'
```

Update priority and reminder:
```bash
curl -X PUT "http://localhost:5000/api/todo/1?userid=1" \
  -H "Content-Type: application/json" \
  -d '{
    "priority": "high",
    "reminder": true
  }'
```

Update due date:
```bash
curl -X PUT "http://localhost:5000/api/todo/1?userid=1" \
  -H "Content-Type: application/json" \
  -d '{
    "duedate": "2025-12-20",
    "deadline": "2025-12-20T18:00:00"
  }'
```

---

### 5. Delete Todo
Delete a todo task.

**Endpoint:** `DELETE /api/todo/{todo_id}`

**Path Parameters:**
- `todo_id` (integer, required) - The ID of the todo

**Query Parameters:**
- `userid` (optional) - **Filter by user ID to ensure user owns the task (recommended for security)**

**Response:** `200 OK`
```json
{
  "message": "Todo deleted successfully",
  "todo_id": 1,
  "task_name": "Book flight to New York"
}
```

**Error Response:** `404 Not Found`
```json
{
  "detail": "Todo not found"
}
```

**cURL Example:**
```bash
# Delete with user verification (recommended)
curl -X DELETE "http://localhost:5000/api/todo/1?userid=1"

# Delete without user verification
curl -X DELETE "http://localhost:5000/api/todo/1"
```

---

## Data Model

### Todo Object
```json
{
  "id": "integer - Unique identifier",
  "userid": "integer - User ID from Google SSO (required, links task to user)",
  "task_name": "string - Task name (required)",
  "task_details": "string - Detailed description (optional)",
  "task_type": "string - Task category/type (optional)",
  "priority": "string - Priority level (optional)",
  "duedate": "date - Due date YYYY-MM-DD (optional)",
  "deadline": "datetime - Deadline with time ISO format (optional)",
  "reminder": "boolean - Reminder flag (default: false)",
  "action": "string - Current status/action (optional)",
  "isBookable": "boolean - Bookable flag (default: false)",
  "bookingType": "string - Type of booking like flight, hotel, restaurant, appointment (optional)",
  "bookingDetails": "object - JSON object with structured booking data (departure, return, budget, preferences, etc.) (optional)",
  "created_at": "datetime - Creation timestamp",
  "updated_at": "datetime - Last update timestamp"
}
```

---

## Common Use Cases

### 1. Create a Travel Task
```bash
curl -X POST "http://localhost:5000/api/todo/" \
  -H "Content-Type: application/json" \
  -d '{
    "userid": 1,
    "task_name": "Book hotel in Paris",
    "task_details": "Reserve 3-star hotel near Eiffel Tower for 5 nights",
    "task_type": "travel",
    "priority": "high",
    "duedate": "2025-12-16",
    "reminder": true,
    "action": "pending",
    "isBookable": true,
    "bookingType": "hotel",
    "bookingDetails": {
      "checkIn": "2025-12-20",
      "checkOut": "2025-12-25",
      "roomType": "Double",
      "location": "Near Eiffel Tower",
      "budget": {
        "amount": 150,
        "currency": "EUR",
        "perNight": true
      },
      "preferences": {
        "floor": "high",
        "view": "city"
      }
    }
  }'
```

### 2. Get All High Priority Tasks for a User
```bash
curl -X GET "http://localhost:5000/api/todo/?userid=1&priority=high"
```

### 3. Get All Tasks with Reminders for a User
```bash
curl -X GET "http://localhost:5000/api/todo/?userid=1&reminder=true"
```

### 4. Mark Task as Completed
```bash
curl -X PUT "http://localhost:5000/api/todo/5?userid=1" \
  -H "Content-Type: application/json" \
  -d '{"action": "completed"}'
```

### 5. Update Task Priority
```bash
curl -X PUT "http://localhost:5000/api/todo/5?userid=1" \
  -H "Content-Type: application/json" \
  -d '{"priority": "urgent"}'
```

---

## Error Responses

### 404 Not Found
```json
{
  "detail": "Todo not found"
}
```

### 422 Validation Error
```json
{
  "detail": [
    {
      "loc": ["body", "task_name"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

---

## Database Information

- **Database:** `todo.db` (SQLite)
- **Location:** Root directory of the project
- **Separate from main database:** Yes (uses separate database connection)
- **Auto-initialization:** Yes (created automatically on server startup)

---

## Example Workflow

### Creating and Managing a Task Lifecycle

1. **Create a task:**
```bash
curl -X POST "http://localhost:5000/api/todo/" \
  -H "Content-Type: application/json" \
  -d '{
    "userid": 1,
    "task_name": "Renew car insurance",
    "task_type": "personal",
    "priority": "medium",
    "duedate": "2025-12-20",
    "reminder": true,
    "action": "pending",
    "isBookable": false,
    "bookingType": null
  }'
# Returns: {"id": 10, "userid": 1, ...}
```

2. **Mark as in progress:**
```bash
curl -X PUT "http://localhost:5000/api/todo/10?userid=1" \
  -H "Content-Type: application/json" \
  -d '{"action": "in_progress"}'
```

3. **Update priority:**
```bash
curl -X PUT "http://localhost:5000/api/todo/10?userid=1" \
  -H "Content-Type: application/json" \
  -d '{"priority": "high"}'
```

4. **Mark as completed:**
```bash
curl -X PUT "http://localhost:5000/api/todo/10?userid=1" \
  -H "Content-Type: application/json" \
  -d '{"action": "completed", "reminder": false}'
```

5. **Delete task (optional):**
```bash
curl -X DELETE "http://localhost:5000/api/todo/10?userid=1"
```

---

## Notes

1. All date fields should be in `YYYY-MM-DD` format
2. All datetime fields should be in ISO format (e.g., `2025-12-15T17:00:00`)
3. The `updated_at` field is automatically updated on every PUT request
4. Tasks are automatically sorted by due date (soonest first) when listing
5. Use the `reminder` flag to mark tasks that need notification/alert systems
6. The `action` field can be used to track task status (e.g., "pending", "in_progress", "completed", "cancelled")
7. **`userid` is required when creating tasks** - it links the task to a Google SSO user
8. **Use `userid` query parameter in GET/PUT/DELETE** for security to ensure users only access their own tasks
9. The `bookingDetails` field stores JSON objects for structured booking information

---

## Google SSO Integration

All todo tasks are now linked to users via the `userid` field. 

### Quick Start:
1. User logs in via Google SSO
2. Create/get user via `POST /api/users/` (see [GOOGLE_SSO_INTEGRATION.md](./GOOGLE_SSO_INTEGRATION.md))
3. Store the returned `userid` 
4. Include `userid` in all todo operations

### Security Best Practices:
- Always pass `userid` parameter when fetching todos to get only user's tasks
- Always pass `userid` when updating/deleting to prevent unauthorized access
- Frontend should store `userid` after login and include it in all requests

For complete Google SSO integration details, see [GOOGLE_SSO_INTEGRATION.md](./GOOGLE_SSO_INTEGRATION.md)
