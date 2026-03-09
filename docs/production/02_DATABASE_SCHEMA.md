# Production Database Schema

## Overview

This schema supports 2000+ students and 100+ faculty with class/section-based filtering. The schema is already defined in `Database/schema.sql` and supports the production workflow.

## Existing Schema (from Database/schema.sql)

The database uses the following tables:

### 1. Classes Table
Defines class hierarchy (Year-Department-Section)

```sql
CREATE TABLE classes (
    class_id SERIAL PRIMARY KEY,
    batch_year INTEGER NOT NULL,
    department VARCHAR(50) NOT NULL,
    year INTEGER NOT NULL,
    section VARCHAR(10) NOT NULL,
    CONSTRAINT unique_class UNIQUE (batch_year, department, year, section)
);
```

**Example:** `year=2, department='CSE', section='A'` → **2-CSE-A**

### 2. Students Table
```sql
CREATE TABLE students (
    roll_no VARCHAR(20) PRIMARY KEY,
    student_face_embedding vector(128) NOT NULL,
    class_id INTEGER NOT NULL REFERENCES classes(class_id)
);
```

### 3. Faculty Table
```sql
CREATE TABLE faculty (
    faculty_id SERIAL PRIMARY KEY,
    faculty_face_embedding vector(128) NOT NULL,
    department VARCHAR(50) NOT NULL
);
```

### 4. Subjects Table
```sql
CREATE TABLE subjects (
    subject_id SERIAL PRIMARY KEY,
    subject_name VARCHAR(100) NOT NULL UNIQUE
);
```

### 5. Active Sessions Table
```sql
CREATE TABLE active_sessions (
    session_id SERIAL PRIMARY KEY,
    faculty_id INTEGER NOT NULL REFERENCES faculty(faculty_id),
    subject_id INTEGER NOT NULL REFERENCES subjects(subject_id),
    class_id INTEGER NOT NULL REFERENCES classes(class_id),
    session_date DATE NOT NULL DEFAULT CURRENT_DATE,
    started_at TIMESTAMP NOT NULL DEFAULT NOW(),
    ended_at TIMESTAMP,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT unique_active_session UNIQUE (faculty_id, subject_id, class_id, session_date)
);
```

**Key Point:** Faculty directly selects subject and class when starting session - no pre-assignment needed

### 6. Attendance Table
```sql
CREATE TABLE attendance (
    attendance_id SERIAL PRIMARY KEY,
    roll_no VARCHAR(20) NOT NULL REFERENCES students(roll_no),
    session_id INTEGER NOT NULL REFERENCES active_sessions(session_id),
    marked_by INTEGER NOT NULL REFERENCES faculty(faculty_id),
    status VARCHAR(20) NOT NULL DEFAULT 'present',
    verification_method VARCHAR(20) NOT NULL DEFAULT 'face_recognition',
    marked_at TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT unique_attendance UNIQUE (roll_no, session_id)
);
```

## Additional Indexes for Production (2000+ students)

Add these to the existing indexes in `Database/schema.sql`:

```sql
-- Session indexes
CREATE INDEX idx_sessions_faculty ON active_sessions(faculty_id);
CREATE INDEX idx_sessions_subject ON active_sessions(subject_id);
CREATE INDEX idx_sessions_class ON active_sessions(class_id);
CREATE INDEX idx_attendance_composite ON attendance(roll_no, session_id);

-- Vector similarity indexes (CRITICAL for 2000+ students)
CREATE INDEX idx_student_face_embedding_ivfflat 
ON students USING ivfflat (student_face_embedding vector_cosine_ops) 
WITH (lists = 100);

CREATE INDEX idx_faculty_face_embedding_ivfflat 
ON faculty USING ivfflat (faculty_face_embedding vector_cosine_ops) 
WITH (lists = 50);
```

## Class Filtering Workflow

### Faculty Starts Session

1. Faculty selects: **Subject** + **Class** (e.g., "Data Structures" for "2-CSE-A")
2. Backend creates session directly:
```sql
INSERT INTO active_sessions (faculty_id, subject_id, class_id)
VALUES (?, ?, ?);
```

### Student Views Active Sessions

1. Get student's `class_id`:
```sql
SELECT class_id FROM students WHERE roll_no = '24CSE045';
```

2. Get active sessions for that class only:
```sql
SELECT 
    s.session_id,
    sub.subject_name,
    f.faculty_id,
    s.started_at
FROM active_sessions s
JOIN subjects sub ON s.subject_id = sub.subject_id
JOIN faculty f ON s.faculty_id = f.faculty_id
WHERE s.is_active = TRUE 
  AND s.class_id = ?;  -- Student's class_id
```

### Student Marks Attendance

1. Verify student belongs to session's class:
```sql
SELECT 1
FROM active_sessions s
JOIN students st ON st.class_id = s.class_id
WHERE s.session_id = ? 
  AND st.roll_no = ?
  AND s.is_active = TRUE;
```

2. If verified, mark attendance

## Sample Data for Production

### Classes (2000+ students across multiple classes)
```sql
INSERT INTO classes (batch_year, department, year, section) VALUES
(2024, 'CSE', 2, 'A'),
(2024, 'CSE', 2, 'B'),
(2024, 'CSE', 2, 'C'),
(2024, 'ECE', 2, 'A'),
(2024, 'ECE', 2, 'B'),
(2024, 'AIML', 2, 'A'),
(2023, 'CSE', 3, 'A'),
(2023, 'CSE', 3, 'B');
```

### Subjects
```sql
INSERT INTO subjects (subject_name) VALUES
('Data Structures'),
('Operating Systems'),
('Database Management'),
('Computer Networks');
```

### Faculty
```sql
INSERT INTO faculty (faculty_face_embedding, department) VALUES
('[0.1, 0.2, ...]', 'CSE'),
('[0.3, 0.4, ...]', 'ECE');
```

### Students
```sql
INSERT INTO students (roll_no, student_face_embedding, class_id) VALUES
('24CSE001', '[0.5, 0.6, ...]', 1),  -- 2-CSE-A
('24CSE002', '[0.7, 0.8, ...]', 1),  -- 2-CSE-A
('24CSE060', '[0.9, 0.1, ...]', 2);  -- 2-CSE-B
```

## Key Queries

### Get all classes (for faculty dropdown)
```sql
SELECT 
    class_id,
    CONCAT(year, '-', department, '-', section) as class_name
FROM classes
ORDER BY year, department, section;
```

### Get active sessions for a class
```sql
SELECT 
    s.session_id,
    sub.subject_name,
    f.faculty_id,
    s.started_at
FROM active_sessions s
JOIN subjects sub ON s.subject_id = sub.subject_id
JOIN faculty f ON s.faculty_id = f.faculty_id
WHERE s.is_active = TRUE 
  AND s.class_id = ?;
```

### Get students count per class
```sql
SELECT 
    CONCAT(c.year, '-', c.department, '-', c.section) as class_name,
    COUNT(s.roll_no) as student_count
FROM classes c
LEFT JOIN students s ON s.class_id = c.class_id
GROUP BY c.class_id, c.year, c.department, c.section
ORDER BY c.year, c.department, c.section;
```

## Data Relationships

```
classes (1) ←──── (N) students
classes (1) ←──── (N) active_sessions
faculty (1) ←──── (N) active_sessions
subjects (1) ←──── (N) active_sessions
active_sessions (1) ←──── (N) attendance
students (1) ←──── (N) attendance
```

## Scalability Notes

- **IVFFlat Index:** Optimized for 2000 students (lists=100)
- **Connection Pooling:** 20 base + 40 overflow
- **Class Filtering:** Reduces query load by limiting sessions to relevant class
- **Partitioning:** Consider for attendance table after 1 year of data

---

**Schema Location:** `Database/schema.sql`  
**Supports:** 2000+ students, 100+ faculty  
**Last Updated:** March 9, 2026
