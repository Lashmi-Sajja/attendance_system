"""add period_hour to attendance

Revision ID: add_period_hour
Revises: remove_dept_sections
Create Date: 2026-02-10 21:06:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = 'add_period_hour'
down_revision = 'remove_dept_sections'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('attendance_records', sa.Column('period_hour', sa.Integer(), nullable=True))
    
    # Set default value for existing records (if any)
    op.execute("UPDATE attendance_records SET period_hour = 9 WHERE period_hour IS NULL")
    
    # Make it non-nullable
    op.alter_column('attendance_records', 'period_hour', nullable=False)
    
    # Add unique constraint
    op.create_unique_constraint('unique_student_date_hour', 'attendance_records', 
                                ['student_id', 'attendance_date', 'period_hour'])


def downgrade():
    op.drop_constraint('unique_student_date_hour', 'attendance_records', type_='unique')
    op.drop_column('attendance_records', 'period_hour')
