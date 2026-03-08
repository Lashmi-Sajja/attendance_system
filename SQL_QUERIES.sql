-- ============================================
-- USEFUL SQL QUERIES FOR ATTENDANCE SYSTEM
-- ============================================

-- ============================================
-- BASIC QUERIES
-- ============================================

-- View all students (first 10)
SELECT roll_number, role FROM users LIMIT 10;

-- Count total students
SELECT COUNT(*) FROM users;

-- Count students with face embeddings
SELECT COUNT(*) FROM users WHERE face_embedding IS NOT NULL;

-- ============================================
-- BRANCH-WISE QUERIES
-- ============================================

-- Count by branch
SELECT 
    CASE 
        WHEN roll_number LIKE '24WH1A02%' THEN 'EEE'
        WHEN roll_number LIKE '24WH1A04%' THEN 'ECE'
        WHEN roll_number LIKE '24WH1A05%' THEN 'CSE'
        WHEN roll_number LIKE '24WH1A66%' THEN 'AIML'
        ELSE 'Other'
    END as branch,
    COUNT(*) as total
FROM users 
GROUP BY branch
ORDER BY branch;

-- View CSE students only
SELECT roll_number FROM users WHERE roll_number LIKE '24WH1A05%' ORDER BY roll_number;

-- View ECE students only
SELECT roll_number FROM users WHERE roll_number LIKE '24WH1A04%' ORDER BY roll_number;

-- View EEE students only
SELECT roll_number FROM users WHERE roll_number LIKE '24WH1A02%' ORDER BY roll_number;

-- View AIML students only
SELECT roll_number FROM users WHERE roll_number LIKE '24WH1A66%' ORDER BY roll_number;

-- ============================================
-- SEARCH QUERIES
-- ============================================

-- Search specific student
SELECT * FROM users WHERE roll_number = '24WH1A0527';

-- Search by partial roll number
SELECT roll_number FROM users WHERE roll_number LIKE '24WH1A05%' LIMIT 20;

-- ============================================
-- FACE EMBEDDING CHECKS
-- ============================================

-- Check who has face embeddings
SELECT roll_number, 
       CASE WHEN face_embedding IS NOT NULL THEN 'YES' ELSE 'NO' END as has_face
FROM users 
ORDER BY roll_number
LIMIT 20;

-- Count students WITHOUT face embeddings
SELECT COUNT(*) FROM users WHERE face_embedding IS NULL;

-- List students WITHOUT face embeddings
SELECT roll_number FROM users WHERE face_embedding IS NULL;

-- ============================================
-- ATTENDANCE QUERIES
-- ============================================

-- View all attendance records
SELECT * FROM attendance_records ORDER BY attendance_date DESC LIMIT 20;

-- Count attendance by date
SELECT attendance_date, COUNT(*) as present_count 
FROM attendance_records 
GROUP BY attendance_date 
ORDER BY attendance_date DESC;

-- View active sessions
SELECT * FROM attendance_sessions WHERE is_active = true;

-- ============================================
-- MAINTENANCE QUERIES
-- ============================================

-- Delete student by roll number
-- DELETE FROM users WHERE roll_number = '24WH1A0527';

-- Update student role
-- UPDATE users SET role = 'faculty' WHERE roll_number = '24WH1A0527';

-- Clear all face embeddings (use with caution!)
-- UPDATE users SET face_embedding = NULL;

-- Delete all students (use with caution!)
-- DELETE FROM users;

-- ============================================
-- TABLE STRUCTURE
-- ============================================

-- Show users table structure
\d users

-- Show all tables
\dt

-- Show attendance_records structure
\d attendance_records

-- Show attendance_sessions structure
\d attendance_sessions

-- ============================================
-- PSQL COMMANDS
-- ============================================

-- \q              -- Quit
-- \dt             -- List all tables
-- \d table_name   -- Show table structure
-- \l              -- List all databases
-- \c database     -- Connect to database
-- \?              -- Help
