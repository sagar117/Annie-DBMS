-- Migration script to add bookingType and bookingDetails columns to todo table
-- Run this with: sqlite3 todo.db < scripts/add_bookingType_to_todo.sql

-- Add isBookable column (if not exists)
ALTER TABLE todo ADD COLUMN isBookable BOOLEAN DEFAULT 0;

-- Add bookingType column
ALTER TABLE todo ADD COLUMN bookingType TEXT;

-- Add bookingDetails column (stored as TEXT for JSON in SQLite)
-- SQLite doesn't have a native JSON type, but SQLAlchemy's JSON column stores it as TEXT
ALTER TABLE todo ADD COLUMN bookingDetails TEXT;

-- Verify the change
.schema todo
