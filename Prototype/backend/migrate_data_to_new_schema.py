"""
Data Migration Script: Old Schema (users) → New Schema (students/faculty)

This script migrates data from the simplified prototype schema to the production schema.

Run AFTER applying the Alembic migration: migrate_to_prod_schema
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import DATABASE_URL

def migrate_data():
    engine = create_engine(DATABASE_URL)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        print("Starting data migration...")
        
        # 1. Create default class for existing students
        print("\n1. Creating default class...")
        session.execute(text("""
            INSERT INTO classes (batch_year, department, year, section)
            VALUES (2024, 'CSE', 3, 'A')
            ON CONFLICT DO NOTHING
            RETURNING class_id
        """))
        session.commit()
        
        # Get the class_id
        result = session.execute(text("SELECT class_id FROM classes LIMIT 1"))
        class_id = result.scalar()
        print(f"   Default class_id: {class_id}")
        
        # 2. Migrate students from users table
        print("\n2. Migrating students...")
        result = session.execute(text("""
            INSERT INTO students (roll_no, student_face_embedding, class_id)
            SELECT 
                COALESCE(full_name, id::text) as roll_no,
                face_embedding,
                :class_id
            FROM users
            WHERE role = 'student'
            ON CONFLICT (roll_no) DO NOTHING
            RETURNING roll_no
        """), {"class_id": class_id})
        student_count = len(result.fetchall())
        session.commit()
        print(f"   Migrated {student_count} students")
        
        # 3. Migrate faculty from users table
        print("\n3. Migrating faculty...")
        result = session.execute(text("""
            INSERT INTO faculty (faculty_face_embedding, department)
            SELECT 
                face_embedding,
                'General' as department
            FROM users
            WHERE role = 'faculty'
            RETURNING faculty_id
        """))
        faculty_count = len(result.fetchall())
        session.commit()
        print(f"   Migrated {faculty_count} faculty members")
        
        # 4. Create default subject
        print("\n4. Creating default subject...")
        session.execute(text("""
            INSERT INTO subjects (subject_name)
            VALUES ('General Subject')
            ON CONFLICT (subject_name) DO NOTHING
        """))
        session.commit()
        
        result = session.execute(text("SELECT subject_id FROM subjects LIMIT 1"))
        subject_id = result.scalar()
        print(f"   Default subject_id: {subject_id}")
        
        # 5. Create faculty assignments
        print("\n5. Creating faculty assignments...")
        result = session.execute(text("""
            INSERT INTO faculty_assignments (faculty_id, subject_id, class_id, total_sessions)
            SELECT 
                f.faculty_id,
                :subject_id,
                :class_id,
                0
            FROM faculty f
            ON CONFLICT (faculty_id, subject_id, class_id) DO NOTHING
            RETURNING assign_id
        """), {"subject_id": subject_id, "class_id": class_id})
        assignment_count = len(result.fetchall())
        session.commit()
        print(f"   Created {assignment_count} faculty assignments")
        
        # 6. Migrate active sessions (if any exist in old schema)
        print("\n6. Migrating active sessions...")
        try:
            # Check if attendance_sessions table exists
            result = session.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'attendance_sessions'
                )
            """))
            table_exists = result.scalar()
            
            if table_exists:
                # Get first assignment_id for migration
                result = session.execute(text("SELECT assign_id FROM faculty_assignments LIMIT 1"))
                assign_id = result.scalar()
                
                if assign_id:
                    result = session.execute(text("""
                        INSERT INTO active_sessions (assign_id, session_date, started_at, ended_at, is_active)
                        SELECT 
                            :assign_id,
                            session_date,
                            started_at,
                            ended_at,
                            is_active
                        FROM attendance_sessions
                        ON CONFLICT (assign_id, session_date) DO NOTHING
                        RETURNING session_id
                    """), {"assign_id": assign_id})
                    session_count = len(result.fetchall())
                    session.commit()
                    print(f"   Migrated {session_count} sessions")
                else:
                    print("   No assignments found, skipping session migration")
            else:
                print("   Old attendance_sessions table not found, skipping")
        except Exception as e:
            print(f"   Warning: Could not migrate sessions: {e}")
            session.rollback()
        
        print("\n✅ Data migration completed successfully!")
        print("\nSummary:")
        print(f"  - Students migrated: {student_count}")
        print(f"  - Faculty migrated: {faculty_count}")
        print(f"  - Assignments created: {assignment_count}")
        
        # Show current counts
        print("\n📊 Current database state:")
        result = session.execute(text("SELECT COUNT(*) FROM classes"))
        print(f"  - Classes: {result.scalar()}")
        
        result = session.execute(text("SELECT COUNT(*) FROM students"))
        print(f"  - Students: {result.scalar()}")
        
        result = session.execute(text("SELECT COUNT(*) FROM faculty"))
        print(f"  - Faculty: {result.scalar()}")
        
        result = session.execute(text("SELECT COUNT(*) FROM subjects"))
        print(f"  - Subjects: {result.scalar()}")
        
        result = session.execute(text("SELECT COUNT(*) FROM faculty_assignments"))
        print(f"  - Assignments: {result.scalar()}")
        
        result = session.execute(text("SELECT COUNT(*) FROM active_sessions"))
        print(f"  - Active sessions: {result.scalar()}")
        
    except Exception as e:
        print(f"\n❌ Error during migration: {e}")
        session.rollback()
        raise
    finally:
        session.close()

if __name__ == "__main__":
    print("=" * 70)
    print("DATA MIGRATION: users → students/faculty")
    print("=" * 70)
    
    response = input("\n⚠️  This will migrate data from old schema to new schema.\nContinue? (yes/no): ")
    if response.lower() == 'yes':
        migrate_data()
    else:
        print("Migration cancelled.")
