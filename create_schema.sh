#!/bin/bash
# Run migrations inside Docker container

docker exec attendance_full_db psql -U attendance_user -d attendance_full <<'EOF'
-- Enable extensions
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create users table
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    full_name VARCHAR NOT NULL,
    roll_number VARCHAR UNIQUE,
    role VARCHAR NOT NULL,
    face_embedding vector(128) NOT NULL
);

-- Create attendance_sessions table
CREATE TABLE IF NOT EXISTS attendance_sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    faculty_id UUID NOT NULL REFERENCES users(id),
    class_name TEXT NOT NULL,
    period_hour SMALLINT NOT NULL CHECK (period_hour IN (9, 10, 11, 13, 14, 15)),
    session_date DATE NOT NULL,
    started_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_active BOOLEAN DEFAULT TRUE,
    ended_at TIMESTAMP WITH TIME ZONE,
    UNIQUE(faculty_id, session_date, period_hour)
);

-- Create attendance_records table
CREATE TABLE IF NOT EXISTS attendance_records (
    id SERIAL PRIMARY KEY,
    student_id UUID NOT NULL REFERENCES users(id),
    attendance_date DATE NOT NULL,
    period_hour INTEGER NOT NULL,
    status VARCHAR NOT NULL DEFAULT 'present',
    session_id UUID REFERENCES attendance_sessions(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(student_id, attendance_date, period_hour)
);

-- Create alembic_version table
CREATE TABLE IF NOT EXISTS alembic_version (
    version_num VARCHAR(32) NOT NULL PRIMARY KEY
);

-- Mark as migrated
INSERT INTO alembic_version (version_num) VALUES ('fa01fe6e9031') ON CONFLICT DO NOTHING;

EOF

echo "✅ Database schema created successfully!"
