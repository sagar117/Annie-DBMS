"""
Migration script to add isBookable, bookingType, and bookingDetails columns to existing todo.db
Run this script to update your existing database: python scripts/migrate_add_bookingType.py

Note: SQLite doesn't have a native JSON type. SQLAlchemy's JSON column stores JSON as TEXT in SQLite,
which is then automatically serialized/deserialized by SQLAlchemy.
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
        if "isBookable" not in columns:
            migrations_needed.append(("isBookable", "BOOLEAN DEFAULT 0"))
        if "bookingType" not in columns:
            migrations_needed.append(("bookingType", "TEXT"))
        if "bookingDetails" not in columns:
            migrations_needed.append(("bookingDetails", "TEXT"))  # JSON stored as TEXT in SQLite
        
        if not migrations_needed:
            print("✅ All booking columns (isBookable, bookingType, bookingDetails) already exist in todo table.")
            conn.close()
            return
        
        # Add the new columns
        for column_name, column_type in migrations_needed:
            print(f"Adding '{column_name}' column to todo table...")
            cursor.execute(f"ALTER TABLE todo ADD COLUMN {column_name} {column_type}")
        
        conn.commit()
        
        print(f"✅ Successfully added {len(migrations_needed)} column(s) to todo table!")
        
        # Verify the changes
        cursor.execute("PRAGMA table_info(todo)")
        columns = cursor.fetchall()
        print("\nCurrent todo table schema:")
        for col in columns:
            print(f"  - {col[1]} ({col[2]})")
        
        print("\n📝 Note: bookingDetails is stored as TEXT in SQLite.")
        print("   SQLAlchemy will automatically handle JSON serialization/deserialization.")
        
        conn.close()
        
    except sqlite3.Error as e:
        print(f"❌ Database error: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    migrate_add_booking_fields()
