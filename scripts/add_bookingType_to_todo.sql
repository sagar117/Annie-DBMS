-- Migration script to add bookingType and bookingDetails columns to todo table
-- Run this with: sqlite3 todo.db < scripts/add_bookingType_to_todo.sql

-- Add bookingType column
ALTER TABLE todo ADD COLUMN bookingType TEXT;

-- Add bookingDetails column
ALTER TABLE todo ADD COLUMN bookingDetails TEXT;

-- Verify the change
.schema todo
