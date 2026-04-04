-- Attendance System Database Schema
-- Run this after creating the database and enabling extensions

-- 1. Classes Table
CREATE TABLE classes (
    class_id SERIAL PRIMARY KEY,
    batch_year INTEGER NOT NULL,
    department VARCHAR(50) NOT NULL,
    year INTEGER NOT NULL,
    section VARCHAR(10) NOT NULL,
    CONSTRAINT unique_class UNIQUE (batch_year, department, year, section)
);

-- 2. Students Table
CREATE TABLE students (
    roll_no VARCHAR(20) PRIMARY KEY,
    student_face_embedding vector(512) NOT NULL,
    class_id INTEGER NOT NULL REFERENCES classes(class_id),
    student_name VARCHAR(100)
);

-- 3. Faculty Table
CREATE TABLE faculty (
    faculty_id SERIAL PRIMARY KEY,
    faculty_face_embedding vector(512) NOT NULL,
    department VARCHAR(50) NOT NULL,
    faculty_name VARCHAR(100),
    jntu_id VARCHAR(50) UNIQUE,
    is_admin BOOLEAN NOT NULL DEFAULT FALSE
);

-- 4. Subjects Table
CREATE TABLE subjects (
    subject_id SERIAL PRIMARY KEY,
    subject_name VARCHAR(100) NOT NULL UNIQUE
);

-- 5. Faculty Assignments Table
CREATE TABLE faculty_assignments (
    assign_id SERIAL PRIMARY KEY,
    faculty_id INTEGER NOT NULL REFERENCES faculty(faculty_id),
    subject_id INTEGER NOT NULL REFERENCES subjects(subject_id),
    class_id INTEGER NOT NULL REFERENCES classes(class_id),
    total_sessions INTEGER NOT NULL DEFAULT 0,
    CONSTRAINT unique_assignment UNIQUE (faculty_id, subject_id, class_id)
);

-- 6. Active Sessions Table (NEW)
CREATE TABLE active_sessions (
    session_id SERIAL PRIMARY KEY,
    assign_id INTEGER NOT NULL REFERENCES faculty_assignments(assign_id),
    session_date DATE NOT NULL DEFAULT CURRENT_DATE,
    started_at TIMESTAMP NOT NULL DEFAULT NOW(),
    ended_at TIMESTAMP,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    -- no full unique constraint here; see partial index below
);

-- 7. Attendance Table
CREATE TABLE attendance (
    attendance_id SERIAL PRIMARY KEY,
    roll_no VARCHAR(20) NOT NULL REFERENCES students(roll_no),
    session_id INTEGER NOT NULL REFERENCES active_sessions(session_id),
    marked_at TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT unique_attendance UNIQUE (roll_no, session_id)
);

-- Create indexes for better performance
CREATE INDEX idx_students_class ON students(class_id);
CREATE INDEX idx_students_embedding ON students USING hnsw (student_face_embedding vector_cosine_ops);
CREATE INDEX idx_faculty_dept ON faculty(department);
CREATE INDEX idx_faculty_embedding ON faculty USING hnsw (faculty_face_embedding vector_cosine_ops);
CREATE INDEX idx_assignments_faculty ON faculty_assignments(faculty_id);
CREATE INDEX idx_assignments_class ON faculty_assignments(class_id);
CREATE INDEX idx_sessions_active ON active_sessions(is_active);
CREATE INDEX idx_sessions_date ON active_sessions(session_date);
-- Only one active session per assignment per day (allows multiple ended sessions)
CREATE UNIQUE INDEX uq_active_session_per_day ON active_sessions (assign_id, session_date) WHERE is_active = TRUE;
CREATE INDEX idx_attendance_student ON attendance(roll_no);
CREATE INDEX idx_attendance_session ON attendance(session_id);
