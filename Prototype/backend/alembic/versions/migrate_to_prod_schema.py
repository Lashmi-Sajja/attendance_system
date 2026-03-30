"""migrate to production schema with classes, students, faculty

Revision ID: migrate_to_prod_schema
Revises: 7683cb7ed722
Create Date: 2026-03-08 22:47:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from pgvector.sqlalchemy import Vector

# revision identifiers, used by Alembic.
revision = 'migrate_to_prod_schema'
down_revision = '7683cb7ed722'
branch_labels = None
depends_on = None


def upgrade():
    # 1. Create classes table
    op.create_table(
        'classes',
        sa.Column('class_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('batch_year', sa.Integer(), nullable=False),
        sa.Column('department', sa.String(50), nullable=False),
        sa.Column('year', sa.Integer(), nullable=False),
        sa.Column('section', sa.String(10), nullable=False),
        sa.PrimaryKeyConstraint('class_id'),
        sa.UniqueConstraint('batch_year', 'department', 'year', 'section', name='unique_class')
    )
    
    # 2. Create students table
    op.create_table(
        'students',
        sa.Column('roll_no', sa.String(20), nullable=False),
        sa.Column('student_face_embedding', Vector(128), nullable=False),
        sa.Column('class_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['class_id'], ['classes.class_id']),
        sa.PrimaryKeyConstraint('roll_no')
    )
    
    # 3. Create faculty table
    op.create_table(
        'faculty',
        sa.Column('faculty_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('faculty_face_embedding', Vector(128), nullable=False),
        sa.Column('department', sa.String(50), nullable=False),
        sa.PrimaryKeyConstraint('faculty_id')
    )
    
    # 4. Create subjects table
    op.create_table(
        'subjects',
        sa.Column('subject_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('subject_name', sa.String(100), nullable=False),
        sa.PrimaryKeyConstraint('subject_id'),
        sa.UniqueConstraint('subject_name')
    )
    
    # 5. Create faculty_assignments table
    op.create_table(
        'faculty_assignments',
        sa.Column('assign_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('faculty_id', sa.Integer(), nullable=False),
        sa.Column('subject_id', sa.Integer(), nullable=False),
        sa.Column('class_id', sa.Integer(), nullable=False),
        sa.Column('total_sessions', sa.Integer(), nullable=False, server_default='0'),
        sa.ForeignKeyConstraint(['faculty_id'], ['faculty.faculty_id']),
        sa.ForeignKeyConstraint(['subject_id'], ['subjects.subject_id']),
        sa.ForeignKeyConstraint(['class_id'], ['classes.class_id']),
        sa.PrimaryKeyConstraint('assign_id'),
        sa.UniqueConstraint('faculty_id', 'subject_id', 'class_id', name='unique_assignment')
    )
    
    # 6. Create active_sessions table
    op.create_table(
        'active_sessions',
        sa.Column('session_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('assign_id', sa.Integer(), nullable=False),
        sa.Column('session_date', sa.Date(), nullable=False, server_default=sa.text('CURRENT_DATE')),
        sa.Column('started_at', sa.DateTime(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('ended_at', sa.DateTime(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.ForeignKeyConstraint(['assign_id'], ['faculty_assignments.assign_id']),
        sa.PrimaryKeyConstraint('session_id'),
        sa.UniqueConstraint('assign_id', 'session_date', name='unique_active_session')
    )
    
    # 7. Create new attendance table
    op.create_table(
        'attendance',
        sa.Column('attendance_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('roll_no', sa.String(20), nullable=False),
        sa.Column('session_id', sa.Integer(), nullable=False),
        sa.Column('marked_at', sa.DateTime(), nullable=False, server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['roll_no'], ['students.roll_no']),
        sa.ForeignKeyConstraint(['session_id'], ['active_sessions.session_id']),
        sa.PrimaryKeyConstraint('attendance_id'),
        sa.UniqueConstraint('roll_no', 'session_id', name='unique_attendance')
    )
    
    # 8. Create indexes for performance
    op.create_index('idx_students_class', 'students', ['class_id'])
    op.create_index('idx_students_embedding', 'students', ['student_face_embedding'], postgresql_using='hnsw', postgresql_ops={'student_face_embedding': 'vector_cosine_ops'})
    
    op.create_index('idx_faculty_dept', 'faculty', ['department'])
    op.create_index('idx_faculty_embedding', 'faculty', ['faculty_face_embedding'], postgresql_using='hnsw', postgresql_ops={'faculty_face_embedding': 'vector_cosine_ops'})
    
    op.create_index('idx_assignments_faculty', 'faculty_assignments', ['faculty_id'])
    op.create_index('idx_assignments_class', 'faculty_assignments', ['class_id'])
    
    op.create_index('idx_sessions_active', 'active_sessions', ['is_active'])
    op.create_index('idx_sessions_date', 'active_sessions', ['session_date'])
    
    op.create_index('idx_attendance_student', 'attendance', ['roll_no'])
    op.create_index('idx_attendance_session', 'attendance', ['session_id'])


def downgrade():
    # Drop indexes
    op.drop_index('idx_attendance_session', table_name='attendance')
    op.drop_index('idx_attendance_student', table_name='attendance')
    op.drop_index('idx_sessions_date', table_name='active_sessions')
    op.drop_index('idx_sessions_active', table_name='active_sessions')
    op.drop_index('idx_assignments_class', table_name='faculty_assignments')
    op.drop_index('idx_assignments_faculty', table_name='faculty_assignments')
    op.drop_index('idx_faculty_embedding', table_name='faculty')
    op.drop_index('idx_faculty_dept', table_name='faculty')
    op.drop_index('idx_students_embedding', table_name='students')
    op.drop_index('idx_students_class', table_name='students')
    
    # Drop tables in reverse order
    op.drop_table('attendance')
    op.drop_table('active_sessions')
    op.drop_table('faculty_assignments')
    op.drop_table('subjects')
    op.drop_table('faculty')
    op.drop_table('students')
    op.drop_table('classes')
