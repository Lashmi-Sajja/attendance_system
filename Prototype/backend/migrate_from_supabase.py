#!/usr/bin/env python3
"""
Migrate data from Supabase to Local PostgreSQL
"""
import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Supabase connection
SUPABASE_URL = "postgresql://postgres:gnanikaomkarini@db.vhniclukukflfeirvkaj.supabase.co:5432/postgres"

# Local PostgreSQL connection
LOCAL_URL = "postgresql://attendance_user:attendance_pass123@localhost:5432/attendance_db"

def migrate_data():
    print("Connecting to databases...")
    source_engine = create_engine(SUPABASE_URL)
    target_engine = create_engine(LOCAL_URL)
    
    tables = ['users', 'classes', 'timetable', 'attendance', 'attendance_sessions']
    
    with source_engine.connect() as source_conn, target_engine.connect() as target_conn:
        for table in tables:
            print(f"\nMigrating {table}...")
            
            # Get data from source
            result = source_conn.execute(text(f"SELECT * FROM {table}"))
            rows = result.fetchall()
            columns = result.keys()
            
            if not rows:
                print(f"  No data in {table}")
                continue
            
            print(f"  Found {len(rows)} rows")
            
            # Insert into target
            placeholders = ', '.join([f':{col}' for col in columns])
            cols = ', '.join(columns)
            insert_query = f"INSERT INTO {table} ({cols}) VALUES ({placeholders}) ON CONFLICT DO NOTHING"
            
            for row in rows:
                row_dict = dict(zip(columns, row))
                target_conn.execute(text(insert_query), row_dict)
            
            target_conn.commit()
            print(f"  ✓ Migrated {len(rows)} rows")
    
    print("\n✓ Migration complete!")

if __name__ == "__main__":
    # Update SUPABASE_URL above with your credentials
    print("Make sure to update SUPABASE_URL in this script first!")
    print("Press Enter to continue or Ctrl+C to cancel...")
    input()
    migrate_data()
