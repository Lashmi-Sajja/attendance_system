"""Add student_name and faculty_name nullable columns

Revision ID: add_name_columns
Revises: arcface_512
Create Date: 2026-04-04
"""
from alembic import op
import sqlalchemy as sa

revision = 'add_name_columns'
down_revision = 'arcface_512'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('students', sa.Column('student_name', sa.String(100), nullable=True))
    op.add_column('faculty', sa.Column('faculty_name', sa.String(100), nullable=True))


def downgrade():
    op.drop_column('faculty', 'faculty_name')
    op.drop_column('students', 'student_name')
