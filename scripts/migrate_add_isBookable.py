"""
Migration script to add isBookable column to existing todo.db
Run this script to update your existing database: python scripts/migrate_add_isBookable.py
"""

import sqlite3
import os

def migrate_add_isBookable():
    db_path = "todo.db"
    
    if not os.path.exists(db_path):
        print(f"❌ Database file '{db_path}' not found. No migration needed.")
        print("The column will be created automatically when the server starts.")
        return
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if column already exists
        cursor.execute("PRAGMA table_info(todo)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if "isBookable" in columns:
            print("✅ Column 'isBookable' already exists in todo table. No migration needed.")
            conn.close()
            return
        
        # Add the new column
        print("Adding 'isBookable' column to todo table...")
        cursor.execute("ALTER TABLE todo ADD COLUMN isBookable BOOLEAN DEFAULT 0")
        conn.commit()
        
        print("✅ Successfully added 'isBookable' column to todo table!")
        
        # Verify the change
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
    migrate_add_isBookable()
