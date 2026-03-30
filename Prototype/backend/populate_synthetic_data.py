"""
Generate synthetic test data for 2000 students + 400 faculty

This creates realistic test data to verify the system can handle scale.
Uses random embeddings (not real faces) for testing purposes.
"""

import os
import sys
import random
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.config import DATABASE_URL

def generate_random_embedding():
    """Generate a random 128-dimensional embedding (normalized)"""
    import math
    embedding = [random.gauss(0, 1) for _ in range(128)]
    # Normalize
    magnitude = math.sqrt(sum(x*x for x in embedding))
    return [x/magnitude for x in embedding]

def populate_test_data(num_students=2000, num_faculty=400):
    engine = create_engine(DATABASE_URL)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        print(f"Generating test data: {num_students} students + {num_faculty} faculty")
        
        # 1. Create classes (4 departments × 4 years × 3 sections = 48 classes)
        print("\n1. Creating classes...")
        departments = ['CSE', 'ECE', 'MECH', 'CIVIL']
        years = [1, 2, 3, 4]
        sections = ['A', 'B', 'C']
        batch_year = 2024
        
        class_ids = []
        for dept in departments:
            for year in years:
                for section in sections:
                    result = session.execute(text("""
                        INSERT INTO classes (batch_year, department, year, section)
                        VALUES (:batch_year, :dept, :year, :section)
                        ON CONFLICT (batch_year, department, year, section) DO UPDATE
                        SET batch_year = EXCLUDED.batch_year
                        RETURNING class_id
                    """), {
                        "batch_year": batch_year,
                        "dept": dept,
                        "year": year,
                        "section": section
                    })
                    class_id = result.scalar()
                    class_ids.append((class_id, dept, year, section))
        
        session.commit()
        print(f"   Created {len(class_ids)} classes")
        
        # 2. Create students (distributed across classes)
        print(f"\n2. Creating {num_students} students...")
        students_per_class = num_students // len(class_ids)
        student_count = 0
        
        for class_id, dept, year, section in class_ids:
            for i in range(students_per_class):
                roll_no = f"{dept}{year}{section}{student_count:04d}"
                embedding = generate_random_embedding()
                
                session.execute(text("""
                    INSERT INTO students (roll_no, student_face_embedding, class_id)
                    VALUES (:roll_no, :embedding, :class_id)
                    ON CONFLICT (roll_no) DO NOTHING
                """), {
                    "roll_no": roll_no,
                    "embedding": str(embedding),
                    "class_id": class_id
                })
                
                student_count += 1
                if student_count % 100 == 0:
                    session.commit()
                    print(f"   Progress: {student_count}/{num_students} students")
        
        session.commit()
        print(f"   ✅ Created {student_count} students")
        
        # 3. Create subjects
        print("\n3. Creating subjects...")
        subjects = [
            'Data Structures', 'Algorithms', 'Database Systems', 'Operating Systems',
            'Computer Networks', 'Software Engineering', 'Machine Learning', 'AI',
            'Web Development', 'Mobile Computing', 'Cloud Computing', 'Cybersecurity'
        ]
        
        subject_ids = []
        for subject_name in subjects:
            result = session.execute(text("""
                INSERT INTO subjects (subject_name)
                VALUES (:name)
                ON CONFLICT (subject_name) DO UPDATE
                SET subject_name = EXCLUDED.subject_name
                RETURNING subject_id
            """), {"name": subject_name})
            subject_id = result.scalar()
            subject_ids.append(subject_id)
        
        session.commit()
        print(f"   Created {len(subject_ids)} subjects")
        
        # 4. Create faculty
        print(f"\n4. Creating {num_faculty} faculty...")
        faculty_ids = []
        
        for i in range(num_faculty):
            dept = random.choice(departments)
            embedding = generate_random_embedding()
            
            result = session.execute(text("""
                INSERT INTO faculty (faculty_face_embedding, department)
                VALUES (:embedding, :dept)
                RETURNING faculty_id
            """), {
                "embedding": str(embedding),
                "dept": dept
            })
            faculty_id = result.scalar()
            faculty_ids.append((faculty_id, dept))
            
            if (i + 1) % 50 == 0:
                session.commit()
                print(f"   Progress: {i+1}/{num_faculty} faculty")
        
        session.commit()
        print(f"   ✅ Created {len(faculty_ids)} faculty")
        
        # 5. Create faculty assignments (each faculty teaches 2-3 subjects to 2-3 classes)
        print("\n5. Creating faculty assignments...")
        assignment_count = 0
        
        for faculty_id, faculty_dept in faculty_ids:
            # Get classes from same department
            dept_classes = [c for c in class_ids if c[1] == faculty_dept]
            
            # Assign 2-3 random subjects
            num_subjects = random.randint(2, 3)
            assigned_subjects = random.sample(subject_ids, num_subjects)
            
            # Assign 2-3 random classes from same department
            num_classes = min(random.randint(2, 3), len(dept_classes))
            assigned_classes = random.sample(dept_classes, num_classes)
            
            for subject_id in assigned_subjects:
                for class_tuple in assigned_classes:
                    class_id = class_tuple[0]
                    
                    session.execute(text("""
                        INSERT INTO faculty_assignments (faculty_id, subject_id, class_id, total_sessions)
                        VALUES (:faculty_id, :subject_id, :class_id, :sessions)
                        ON CONFLICT (faculty_id, subject_id, class_id) DO NOTHING
                    """), {
                        "faculty_id": faculty_id,
                        "subject_id": subject_id,
                        "class_id": class_id,
                        "sessions": random.randint(0, 20)
                    })
                    assignment_count += 1
            
            if faculty_id % 50 == 0:
                session.commit()
        
        session.commit()
        print(f"   ✅ Created {assignment_count} faculty assignments")
        
        # 6. Show summary
        print("\n" + "="*70)
        print("📊 DATABASE POPULATED SUCCESSFULLY")
        print("="*70)
        
        result = session.execute(text("SELECT COUNT(*) FROM classes"))
        print(f"  Classes: {result.scalar()}")
        
        result = session.execute(text("SELECT COUNT(*) FROM students"))
        print(f"  Students: {result.scalar()}")
        
        result = session.execute(text("SELECT COUNT(*) FROM faculty"))
        print(f"  Faculty: {result.scalar()}")
        
        result = session.execute(text("SELECT COUNT(*) FROM subjects"))
        print(f"  Subjects: {result.scalar()}")
        
        result = session.execute(text("SELECT COUNT(*) FROM faculty_assignments"))
        print(f"  Faculty Assignments: {result.scalar()}")
        
        print("\n✅ Ready for scale testing!")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        session.rollback()
        raise
    finally:
        session.close()

if __name__ == "__main__":
    print("="*70)
    print("SYNTHETIC DATA GENERATOR")
    print("="*70)
    print("\nThis will generate test data with random embeddings.")
    print("⚠️  This is for TESTING ONLY - not real facial data.")
    
    response = input("\nGenerate 2000 students + 400 faculty? (yes/no): ")
    if response.lower() == 'yes':
        populate_test_data(num_students=2000, num_faculty=400)
    else:
        print("Cancelled.")
