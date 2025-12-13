"""
Migration script to add bookingType and bookingDetails columns to existing todo.db
Run this script to update your existing database: python scripts/migrate_add_bookingType.py
"""

import sqlite3
import os

def migrate_add_booking_fields():
    db_path = "todo.db"
    
    if not os.path.exists(db_path):
        print(f"❌ Database file '{db_path}' not found. No migration needed.")
        print("The columns will be created automatically when the server starts.")
        return
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check existing columns
        cursor.execute("PRAGMA table_info(todo)")
        columns = [column[1] for column in cursor.fetchall()]
        
        migrations_needed = []
        if "bookingType" not in columns:
            migrations_needed.append("bookingType")
        if "bookingDetails" not in columns:
            migrations_needed.append("bookingDetails")
        
        if not migrations_needed:
            print("✅ Columns 'bookingType' and 'bookingDetails' already exist in todo table. No migration needed.")
            conn.close()
            return
        
        # Add the new columns
        for column in migrations_needed:
            print(f"Adding '{column}' column to todo table...")
            cursor.execute(f"ALTER TABLE todo ADD COLUMN {column} TEXT")
        
        conn.commit()
        
        print(f"✅ Successfully added {', '.join(migrations_needed)} column(s) to todo table!")
        
        # Verify the changes
        cursor.execute("PRAGMA table_info(todo)")
        columns = cursor.fetchall()
        print("\nCurrent todo table schema:")
        for col in columns:
            print(f"  - {col[1]} ({col[2]})")
        
        conn.close()
        
    except sqlite3.Error as e:
        print(f"❌ Database error: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    migrate_add_booking_fields()
