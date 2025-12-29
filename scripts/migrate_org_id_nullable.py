#!/usr/bin/env python3
"""
Migration script to make org_id nullable in calls table.
This allows incoming calls to proceed without requiring an organization.

Run this script once to update your database schema.
"""

import sqlite3
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def migrate_sqlite():
    """Migrate SQLite database to make org_id nullable in calls table"""
    db_path = "annie.db"
    
    if not os.path.exists(db_path):
        print(f"❌ Database file '{db_path}' not found")
        return False
    
    print(f"📦 Migrating database: {db_path}")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Check current schema
        cursor.execute("PRAGMA table_info(calls)")
        columns = cursor.fetchall()
        
        print("\n📋 Current 'calls' table schema:")
        for col in columns:
            col_id, name, type_, notnull, default, pk = col
            print(f"  - {name}: {type_} {'NOT NULL' if notnull else 'NULL'}")
        
        # SQLite doesn't support ALTER COLUMN directly, so we need to:
        # 1. Create new table with correct schema
        # 2. Copy data
        # 3. Drop old table
        # 4. Rename new table
        
        print("\n🔄 Creating new table with nullable org_id...")
        
        cursor.execute("""
            CREATE TABLE calls_new (
                id INTEGER PRIMARY KEY,
                org_id INTEGER,
                patient_id INTEGER,
                deepgram_call_id TEXT,
                twilio_call_sid TEXT,
                status TEXT DEFAULT 'queued',
                start_time DATETIME,
                agent TEXT,
                end_time DATETIME,
                duration_seconds INTEGER,
                transcript TEXT,
                summary TEXT,
                created_at DATETIME,
                FOREIGN KEY (org_id) REFERENCES organizations(id),
                FOREIGN KEY (patient_id) REFERENCES patients(id)
            )
        """)
        
        print("✅ New table created")
        
        # Copy data from old table
        print("📋 Copying data from old table...")
        cursor.execute("""
            INSERT INTO calls_new 
            SELECT * FROM calls
        """)
        
        rows_copied = cursor.rowcount
        print(f"✅ Copied {rows_copied} rows")
        
        # Drop old table
        print("🗑️  Dropping old table...")
        cursor.execute("DROP TABLE calls")
        print("✅ Old table dropped")
        
        # Rename new table
        print("📝 Renaming new table to 'calls'...")
        cursor.execute("ALTER TABLE calls_new RENAME TO calls")
        print("✅ Table renamed")
        
        # Commit changes
        conn.commit()
        
        # Verify new schema
        cursor.execute("PRAGMA table_info(calls)")
        new_columns = cursor.fetchall()
        
        print("\n✅ New 'calls' table schema:")
        for col in new_columns:
            col_id, name, type_, notnull, default, pk = col
            print(f"  - {name}: {type_} {'NOT NULL' if notnull else 'NULL'}")
        
        print("\n✅ Migration completed successfully!")
        return True
        
    except Exception as e:
        print(f"\n❌ Migration failed: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


if __name__ == "__main__":
    print("=" * 60)
    print("Migration: Make org_id nullable in calls table")
    print("=" * 60)
    
    success = migrate_sqlite()
    
    if success:
        print("\n" + "=" * 60)
        print("✅ MIGRATION COMPLETE")
        print("=" * 60)
        print("\nYou can now:")
        print("1. Restart your server")
        print("2. Incoming calls will work without requiring org/patient")
        sys.exit(0)
    else:
        print("\n" + "=" * 60)
        print("❌ MIGRATION FAILED")
        print("=" * 60)
        print("\nPlease check the error above and try again.")
        sys.exit(1)
