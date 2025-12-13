-- Migration script to add isBookable column to todo table
-- Run this with: sqlite3 todo.db < scripts/add_isBookable_to_todo.sql

-- Add isBookable column with default value False
ALTER TABLE todo ADD COLUMN isBookable BOOLEAN DEFAULT 0;

-- Verify the change
.schema todo
