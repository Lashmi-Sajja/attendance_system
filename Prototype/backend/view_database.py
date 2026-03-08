import psycopg2
import pandas as pd

# Connect to database
conn = psycopg2.connect(
    host="127.0.0.1",
    port=5433,
    database="attendance_full",
    user="attendance_user",
    password="attendance_password"
)

print("=" * 80)
print("DATABASE VIEWER")
print("=" * 80)

# Total count
cur = conn.cursor()
cur.execute("SELECT COUNT(*) FROM users WHERE roll_number IS NOT NULL")
total = cur.fetchone()[0]
print(f"\nTotal Students: {total}")

# By branch
print("\n" + "-" * 80)
print("STUDENTS BY BRANCH")
print("-" * 80)
cur.execute("""
    SELECT 
        CASE 
            WHEN roll_number LIKE '24WH1A02%' THEN 'EEE'
            WHEN roll_number LIKE '24WH1A04%' THEN 'ECE'
            WHEN roll_number LIKE '24WH1A05%' THEN 'CSE'
            WHEN roll_number LIKE '24WH1A66%' THEN 'AIML'
            ELSE 'Other'
        END as branch,
        COUNT(*) as count
    FROM users 
    WHERE roll_number IS NOT NULL
    GROUP BY branch
    ORDER BY branch
""")
for row in cur.fetchall():
    print(f"{row[0]:10} : {row[1]:4} students")

# Sample students from each branch
print("\n" + "-" * 80)
print("SAMPLE STUDENTS (5 from each branch)")
print("-" * 80)

branches = [
    ('EEE', '24WH1A02%'),
    ('ECE', '24WH1A04%'),
    ('CSE', '24WH1A05%'),
    ('AIML', '24WH1A66%')
]

for branch_name, pattern in branches:
    cur.execute(f"""
        SELECT roll_number, 
               CASE WHEN face_embedding IS NOT NULL THEN 'YES' ELSE 'NO' END as has_face
        FROM users 
        WHERE roll_number LIKE '{pattern}'
        LIMIT 5
    """)
    results = cur.fetchall()
    if results:
        print(f"\n{branch_name}:")
        for roll, has_face in results:
            print(f"  {roll} - Face Embedding: {has_face}")

# Check for missing embeddings
cur.execute("SELECT COUNT(*) FROM users WHERE face_embedding IS NULL")
missing = cur.fetchone()[0]
if missing > 0:
    print(f"\n⚠️  WARNING: {missing} students without face embeddings!")

cur.close()
conn.close()

print("\n" + "=" * 80)
print("To query database directly:")
print("  docker exec -it attendance_full_db psql -U attendance_user -d attendance_full")
print("=" * 80)
