# Google SSO Integration - User Management & Todo API Updates

## Overview

This document describes the integration of Google SSO with the Todo application, including user management and updated Todo APIs with user authentication.

---

## Database Changes

### 1. New Users Table

Stores Google SSO user information:

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    google_id TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    name TEXT,
    given_name TEXT,
    family_name TEXT,
    picture TEXT,
    locale TEXT,
    is_active BOOLEAN DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 2. Todo Table Update

Added `userid` column to link todos with users:

```sql
ALTER TABLE todo ADD COLUMN userid INTEGER REFERENCES users(id);
```

---

## User API Endpoints

### Base URL
```
https://app.carify.health
```

### 1. Create or Get User (Google SSO Login)

**Endpoint:** `POST /api/users/`

**Description:** Creates a new user or returns existing user if google_id already exists. Use this endpoint after Google SSO authentication.

**Request Body:**
```json
{
  "google_id": "1234567890123456789",
  "email": "user@example.com",
  "name": "John Doe",
  "given_name": "John",
  "family_name": "Doe",
  "picture": "https://lh3.googleusercontent.com/a/...",
  "locale": "en"
}
```

**Response:** `200 OK`
```json
{
  "id": 1,
  "google_id": "1234567890123456789",
  "email": "user@example.com",
  "name": "John Doe",
  "given_name": "John",
  "family_name": "Doe",
  "picture": "https://lh3.googleusercontent.com/a/...",
  "locale": "en",
  "is_active": true,
  "created_at": "2025-12-14T10:30:00",
  "updated_at": "2025-12-14T10:30:00"
}
```

**cURL Example:**
```bash
curl -X POST "https://app.carify.health/api/users/" \
  -H "Content-Type: application/json" \
  -d '{
    "google_id": "1234567890123456789",
    "email": "user@example.com",
    "name": "John Doe",
    "given_name": "John",
    "family_name": "Doe",
    "picture": "https://lh3.googleusercontent.com/a/...",
    "locale": "en"
  }'
```

---

### 2. Get User by ID

**Endpoint:** `GET /api/users/{user_id}`

**Response:** `200 OK`
```json
{
  "id": 1,
  "google_id": "1234567890123456789",
  "email": "user@example.com",
  "name": "John Doe",
  "is_active": true,
  "created_at": "2025-12-14T10:30:00",
  "updated_at": "2025-12-14T10:30:00"
}
```

**cURL Example:**
```bash
curl -X GET "https://app.carify.health/api/users/1"
```

---

### 3. Get User by Email

**Endpoint:** `GET /api/users/email/{email}`

**cURL Example:**
```bash
curl -X GET "https://app.carify.health/api/users/email/user@example.com"
```

---

### 4. Get User by Google ID

**Endpoint:** `GET /api/users/google/{google_id}`

**cURL Example:**
```bash
curl -X GET "https://app.carify.health/api/users/google/1234567890123456789"
```

---

## Updated Todo API Endpoints

All Todo endpoints now support `userid` for user-specific filtering and security.

### 1. Create Todo (Updated)

**Endpoint:** `POST /api/todo/`

**Request Body (Now includes userid):**
```json
{
  "userid": 1,
  "task_name": "Book flight to New York",
  "task_details": "Book round trip flight for vacation",
  "task_type": "travel",
  "priority": "high",
  "duedate": "2025-12-20",
  "deadline": "2025-12-20T17:00:00",
  "reminder": true,
  "action": "pending",
  "isBookable": true,
  "bookingType": "flight",
  "bookingDetails": {
    "departure": {"airport": "JFK", "date": "2025-12-20"},
    "return": {"airport": "LGA", "date": "2025-12-27"}
  }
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
  "priority": "high",
  "duedate": "2025-12-20",
  "deadline": "2025-12-20T17:00:00",
  "reminder": true,
  "action": "pending",
  "isBookable": true,
  "bookingType": "flight",
  "bookingDetails": {
    "departure": {"airport": "JFK", "date": "2025-12-20"},
    "return": {"airport": "LGA", "date": "2025-12-27"}
  },
  "created_at": "2025-12-14T10:30:00",
  "updated_at": "2025-12-14T10:30:00"
}
```

---

### 2. List Todos (Updated with userid filter)

**Endpoint:** `GET /api/todo/`

**Query Parameters:**
- `userid` (optional) - **Filter by user ID to get only user's tasks**
- `task_type` (optional) - Filter by task type
- `priority` (optional) - Filter by priority
- `reminder` (optional) - Filter by reminder status
- `page` (optional, default: 1) - Page number
- `limit` (optional, default: 50) - Items per page

**Example - Get all todos for a specific user:**
```bash
curl -X GET "https://app.carify.health/api/todo/?userid=1"
```

**Example - Get high priority todos for a user:**
```bash
curl -X GET "https://app.carify.health/api/todo/?userid=1&priority=high"
```

---

### 3. Get Todo by ID (Updated with userid security)

**Endpoint:** `GET /api/todo/{todo_id}`

**Query Parameters:**
- `userid` (optional) - Filter by user ID to ensure user owns the task

**Example:**
```bash
curl -X GET "https://app.carify.health/api/todo/5?userid=1"
```

This ensures users can only access their own todos.

---

### 4. Update Todo (Updated with userid security)

**Endpoint:** `PUT /api/todo/{todo_id}`

**Query Parameters:**
- `userid` (optional) - Filter by user ID to ensure user owns the task

**Example:**
```bash
curl -X PUT "https://app.carify.health/api/todo/5?userid=1" \
  -H "Content-Type: application/json" \
  -d '{"action": "completed"}'
```

---

### 5. Delete Todo (Updated with userid security)

**Endpoint:** `DELETE /api/todo/{todo_id}`

**Query Parameters:**
- `userid` (optional) - Filter by user ID to ensure user owns the task

**Example:**
```bash
curl -X DELETE "https://app.carify.health/api/todo/5?userid=1"
```

---

## Google SSO Integration Workflow

### 1. User Login Flow

```mermaid
sequenceDiagram
    participant Frontend
    participant Google
    participant Backend
    
    Frontend->>Google: User clicks "Sign in with Google"
    Google->>Frontend: Returns user info (google_id, email, name, etc.)
    Frontend->>Backend: POST /api/users/ with Google user info
    Backend->>Backend: Check if user exists by google_id
    Backend->>Backend: Create new user OR update existing user
    Backend->>Frontend: Return user object with userid
    Frontend->>Frontend: Store userid in session/localStorage
```

### 2. Creating a Todo

```mermaid
sequenceDiagram
    participant Frontend
    participant Backend
    
    Frontend->>Frontend: Get userid from session
    Frontend->>Backend: POST /api/todo/ with userid + task data
    Backend->>Backend: Validate userid exists in users table
    Backend->>Backend: Create todo linked to userid
    Backend->>Frontend: Return created todo
```

### 3. Fetching User's Todos

```mermaid
sequenceDiagram
    participant Frontend
    participant Backend
    
    Frontend->>Frontend: Get userid from session
    Frontend->>Backend: GET /api/todo/?userid=1
    Backend->>Backend: Filter todos by userid
    Backend->>Frontend: Return user's todos only
```

---

## Migration Instructions

### If you have an existing `todo.db` database:

Run the migration script to add the users table and userid column:

```bash
python scripts/migrate_add_users.py
```

### What the migration does:
1. Creates the `users` table with all required fields
2. Adds indexes on `google_id` and `email` for fast lookups
3. Adds `userid` column to the `todo` table
4. Creates an index on `userid` for performance

### Important Note:
⚠️ **Existing todo records will have NULL userid**. You'll need to either:
- Assign them to a default user
- Delete them
- Manually update them with appropriate userids

---

## Security Considerations

1. **Always pass userid parameter** when fetching/updating/deleting todos to ensure users can only access their own data

2. **Frontend should**:
   - Store `userid` after Google SSO login
   - Include `userid` in all todo API calls
   - Clear `userid` on logout

3. **Database constraints**:
   - `userid` has a foreign key reference to `users.id`
   - Cannot create todos for non-existent users
   - Cannot delete users that have todos (unless cascade is configured)

---

## Example Frontend Integration

### After Google SSO Login:
```javascript
// Step 1: Get Google user info
const googleUser = await googleAuth.signIn();

// Step 2: Send to backend to create/get user
const response = await fetch('https://app.carify.health/api/users/', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({
    google_id: googleUser.id,
    email: googleUser.email,
    name: googleUser.name,
    given_name: googleUser.given_name,
    family_name: googleUser.family_name,
    picture: googleUser.picture,
    locale: googleUser.locale
  })
});

const user = await response.json();
// Step 3: Store userid
localStorage.setItem('userid', user.id);
```

### Creating a Todo:
```javascript
const userid = localStorage.getItem('userid');

await fetch('https://app.carify.health/api/todo/', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({
    userid: parseInt(userid),
    task_name: "Book flight",
    task_type: "travel",
    priority: "high",
    // ... other fields
  })
});
```

### Fetching User's Todos:
```javascript
const userid = localStorage.getItem('userid');
const response = await fetch(`https://app.carify.health/api/todo/?userid=${userid}`);
const todos = await response.json();
```

---

## Testing

### Test User Creation:
```bash
curl -X POST "http://localhost:5000/api/users/" \
  -H "Content-Type: application/json" \
  -d '{
    "google_id": "test123",
    "email": "test@example.com",
    "name": "Test User"
  }'
```

### Test Todo Creation with User:
```bash
curl -X POST "http://localhost:5000/api/todo/" \
  -H "Content-Type: application/json" \
  -d '{
    "userid": 1,
    "task_name": "Test Task",
    "priority": "high"
  }'
```

### Test Fetching User's Todos:
```bash
curl -X GET "http://localhost:5000/api/todo/?userid=1"
```

---

## Files Modified/Created

### New Files:
- `app/models_user.py` - User model for Google SSO
- `app/api/users.py` - User management API endpoints
- `scripts/add_users_table.sql` - SQL migration script
- `scripts/migrate_add_users.py` - Python migration script
- `docs/GOOGLE_SSO_INTEGRATION.md` - This documentation

### Modified Files:
- `app/models_todo.py` - Added `userid` foreign key
- `app/schemas.py` - Added `UserCreate`, `UserOut`, updated `TodoCreate` and `TodoOut` with `userid`
- `app/api/todo.py` - All endpoints updated with `userid` filtering
- `app/main.py` - Added users router
