-- Migration script to create users table and add userid column to todo table
-- Run this with: sqlite3 todo.db < scripts/add_users_table.sql

-- Create users table
CREATE TABLE IF NOT EXISTS users (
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

-- Create indexes for users table
CREATE INDEX IF NOT EXISTS idx_users_google_id ON users(google_id);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);

-- Add userid column to todo table
ALTER TABLE todo ADD COLUMN userid INTEGER REFERENCES users(id);

-- Create index for userid in todo table
CREATE INDEX IF NOT EXISTS idx_todo_userid ON todo(userid);

-- Verify the changes
.schema users
.schema todo
