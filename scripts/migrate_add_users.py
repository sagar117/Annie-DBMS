"""
Migration script to create users table and add userid column to todo table
Run this script to update your existing database: python scripts/migrate_add_users.py
"""

import sqlite3
import os

def migrate_add_users_table():
    db_path = "todo.db"
    
    if not os.path.exists(db_path):
        print(f"❌ Database file '{db_path}' not found. No migration needed.")
        print("The tables will be created automatically when the server starts.")
        return
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if users table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
        users_table_exists = cursor.fetchone() is not None
        
        if not users_table_exists:
            print("Creating 'users' table...")
            cursor.execute("""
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
                )
            """)
            
            # Create indexes
            cursor.execute("CREATE INDEX idx_users_google_id ON users(google_id)")
            cursor.execute("CREATE INDEX idx_users_email ON users(email)")
            print("✅ Created 'users' table with indexes")
        else:
            print("✅ 'users' table already exists")
        
        # Check if userid column exists in todo table
        cursor.execute("PRAGMA table_info(todo)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if "userid" not in columns:
            print("Adding 'userid' column to 'todo' table...")
            cursor.execute("ALTER TABLE todo ADD COLUMN userid INTEGER REFERENCES users(id)")
            cursor.execute("CREATE INDEX idx_todo_userid ON todo(userid)")
            print("✅ Added 'userid' column to 'todo' table with index")
        else:
            print("✅ 'userid' column already exists in 'todo' table")
        
        conn.commit()
        
        # Verify the changes
        print("\n" + "="*50)
        print("USERS TABLE SCHEMA:")
        print("="*50)
        cursor.execute("PRAGMA table_info(users)")
        users_columns = cursor.fetchall()
        for col in users_columns:
            print(f"  - {col[1]} ({col[2]})")
        
        print("\n" + "="*50)
        print("TODO TABLE SCHEMA (updated):")
        print("="*50)
        cursor.execute("PRAGMA table_info(todo)")
        todo_columns = cursor.fetchall()
        for col in todo_columns:
            print(f"  - {col[1]} ({col[2]})")
        
        print("\n✅ Migration completed successfully!")
        print("\n📝 NOTE: Existing todo records will have NULL userid.")
        print("   You may need to update them manually or assign a default user.")
        
        conn.close()
        
    except sqlite3.Error as e:
        print(f"❌ Database error: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    migrate_add_users_table()
