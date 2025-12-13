-- Migration script to add bookingType column to todo table
-- Run this with: sqlite3 todo.db < scripts/add_bookingType_to_todo.sql

-- Add bookingType column
ALTER TABLE todo ADD COLUMN bookingType TEXT;

-- Verify the change
.schema todo
