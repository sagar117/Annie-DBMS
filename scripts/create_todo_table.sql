-- SQL Script to Create ToDo Database and Table

-- Create todo table
CREATE TABLE IF NOT EXISTS todo (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_name VARCHAR NOT NULL,
    task_details TEXT,
    task_type VARCHAR,
    priority VARCHAR,
    duedate DATE,
    deadline DATETIME,
    reminder BOOLEAN DEFAULT 0,
    action VARCHAR,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create index on duedate for faster queries
CREATE INDEX IF NOT EXISTS idx_todo_duedate ON todo(duedate);

-- Create index on priority for filtering
CREATE INDEX IF NOT EXISTS idx_todo_priority ON todo(priority);

-- Create index on task_type for filtering
CREATE INDEX IF NOT EXISTS idx_todo_task_type ON todo(task_type);

-- Verify the table
SELECT * FROM todo;
