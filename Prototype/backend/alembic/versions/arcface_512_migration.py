"""ArcFace migration: vector(128) -> vector(512) on students and faculty

Revision ID: arcface_512
Revises: migrate_to_prod_schema
Create Date: 2026-03-31
"""
from alembic import op
from pgvector.sqlalchemy import Vector

revision = 'arcface_512'
down_revision = 'migrate_to_prod_schema'
branch_labels = None
depends_on = None


def upgrade():
    # 1. Drop HNSW indexes — must be removed before column type can change
    op.drop_index('idx_students_embedding', table_name='students')
    op.drop_index('idx_faculty_embedding', table_name='faculty')

    # 2. Truncate all tables that hold embedding-dependent data.
    #    Order respects FK constraints: attendance -> active_sessions ->
    #    faculty_assignments -> students, faculty.
    #    RESTART IDENTITY resets sequences so re-enrollment starts clean.
    op.execute(
        "TRUNCATE TABLE attendance, active_sessions, faculty_assignments, "
        "students, faculty RESTART IDENTITY"
    )

    # 3. Alter embedding columns from vector(128) to vector(512).
    #    Tables are empty so no USING clause is needed.
    op.execute(
        "ALTER TABLE students "
        "ALTER COLUMN student_face_embedding TYPE vector(512)"
    )
    op.execute(
        "ALTER TABLE faculty "
        "ALTER COLUMN faculty_face_embedding TYPE vector(512)"
    )

    # 4. Recreate HNSW indexes with vector_cosine_ops for cosine similarity search
    op.create_index(
        'idx_students_embedding', 'students', ['student_face_embedding'],
        postgresql_using='hnsw',
        postgresql_ops={'student_face_embedding': 'vector_cosine_ops'}
    )
    op.create_index(
        'idx_faculty_embedding', 'faculty', ['faculty_face_embedding'],
        postgresql_using='hnsw',
        postgresql_ops={'faculty_face_embedding': 'vector_cosine_ops'}
    )


def downgrade():
    # Mirror of upgrade — drops indexes, truncates, reverts to vector(128)
    op.drop_index('idx_students_embedding', table_name='students')
    op.drop_index('idx_faculty_embedding', table_name='faculty')

    op.execute(
        "TRUNCATE TABLE attendance, active_sessions, faculty_assignments, "
        "students, faculty RESTART IDENTITY"
    )

    op.execute(
        "ALTER TABLE students "
        "ALTER COLUMN student_face_embedding TYPE vector(128)"
    )
    op.execute(
        "ALTER TABLE faculty "
        "ALTER COLUMN faculty_face_embedding TYPE vector(128)"
    )

    op.create_index(
        'idx_students_embedding', 'students', ['student_face_embedding'],
        postgresql_using='hnsw',
        postgresql_ops={'student_face_embedding': 'vector_cosine_ops'}
    )
    op.create_index(
        'idx_faculty_embedding', 'faculty', ['faculty_face_embedding'],
        postgresql_using='hnsw',
        postgresql_ops={'faculty_face_embedding': 'vector_cosine_ops'}
    )
