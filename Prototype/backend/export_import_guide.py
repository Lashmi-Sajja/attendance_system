#!/usr/bin/env python3
"""
Export data from deployed backend API and import to local database
"""
import requests
import json
from sqlalchemy import create_engine, text

# Your deployed backend
API_URL = "https://attendance-system-rs9e.onrender.com"

# Local database
LOCAL_URL = "postgresql://attendance_user:attendance_pass123@localhost:5432/attendance_db"

def export_and_import():
    print("This script requires API endpoints to export data.")
    print("Since the backend doesn't have export endpoints, you have two options:\n")
    
    print("Option 1: Use Supabase Dashboard")
    print("  1. Go to https://supabase.com/dashboard")
    print("  2. Select your project")
    print("  3. Go to Table Editor")
    print("  4. Export each table as CSV")
    print("  5. Import CSVs to local PostgreSQL\n")
    
    print("Option 2: Direct SQL dump (if you have psql access)")
    print("  Run this from a machine with IPv4 connectivity:")
    print("  PGPASSWORD='gnanikaomkarini' pg_dump \\")
    print("    -h db.vhniclukukflfeirvkaj.supabase.co \\")
    print("    -U postgres -d postgres \\")
    print("    --data-only --column-inserts \\")
    print("    -t users -t classes -t timetable -t attendance -t attendance_sessions \\")
    print("    > supabase_data.sql")
    print("\n  Then import:")
    print("  psql -U attendance_user -d attendance_db -f supabase_data.sql\n")
    
    print("Option 3: Just re-enroll users locally")
    print("  Since you just enrolled faculty and student locally,")
    print("  you can continue testing with the local data!")

if __name__ == "__main__":
    export_and_import()
