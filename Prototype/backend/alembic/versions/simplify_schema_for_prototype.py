"""simplify schema for prototype

Revision ID: simplify_prototype
Revises: 21db691704fd
Create Date: 2026-02-10 09:12:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'simplify_prototype'
down_revision = '21db691704fd'
branch_labels = None
depends_on = None


def upgrade():
    # Drop foreign key constraints from attendance_records
    op.drop_constraint('attendance_records_timetable_id_fkey', 'attendance_records', type_='foreignkey')
    
    # Drop timetable_id column from attendance_records
    op.drop_column('attendance_records', 'timetable_id')
    
    # Drop tables that are no longer needed
    op.drop_table('timetable')
    op.drop_table('classes')
    op.drop_table('faculty')
    op.drop_table('students')


def downgrade():
    # Recreate students table
    op.create_table('students',
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('user_id')
    )
    
    # Recreate faculty table
    op.create_table('faculty',
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('user_id')
    )
    
    # Recreate classes table
    op.create_table('classes',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('uuid_generate_v4()'), nullable=False),
        sa.Column('class_name', sa.String(), nullable=False),
        sa.Column('class_code', sa.String(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('class_code')
    )
    
    # Recreate timetable table
    op.create_table('timetable',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('uuid_generate_v4()'), nullable=False),
        sa.Column('class_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('faculty_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('day_of_week', sa.Enum('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday', name='day_of_week'), nullable=False),
        sa.Column('period', sa.SmallInteger(), nullable=False),
        sa.ForeignKeyConstraint(['class_id'], ['classes.id'], ),
        sa.ForeignKeyConstraint(['faculty_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Add timetable_id back to attendance_records
    op.add_column('attendance_records', sa.Column('timetable_id', postgresql.UUID(as_uuid=True), nullable=False))
    op.create_foreign_key('attendance_records_timetable_id_fkey', 'attendance_records', 'timetable', ['timetable_id'], ['id'])
