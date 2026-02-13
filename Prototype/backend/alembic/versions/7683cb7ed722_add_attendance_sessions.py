"""add_attendance_sessions

Revision ID: 7683cb7ed722
Revises: add_period_hour
Create Date: 2026-02-13 10:43:38.216069

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7683cb7ed722'
down_revision: Union[str, Sequence[str], None] = 'add_period_hour'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Create attendance_sessions table
    op.create_table(
        'attendance_sessions',
        sa.Column('id', sa.UUID(), nullable=False, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('faculty_id', sa.UUID(), nullable=False),
        sa.Column('class_name', sa.Text(), nullable=False),
        sa.Column('period_hour', sa.SmallInteger(), nullable=False),
        sa.Column('session_date', sa.Date(), nullable=False),
        sa.Column('started_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()')),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('true')),
        sa.Column('ended_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['faculty_id'], ['users.id']),
        sa.CheckConstraint('period_hour IN (9, 10, 11, 13, 14, 15)', name='valid_period_hour'),
        sa.UniqueConstraint('faculty_id', 'session_date', 'period_hour', name='unique_session')
    )
    
    # Add session_id column to attendance_records
    op.add_column('attendance_records', sa.Column('session_id', sa.UUID(), nullable=True))
    op.create_foreign_key('fk_attendance_session', 'attendance_records', 'attendance_sessions', ['session_id'], ['id'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('fk_attendance_session', 'attendance_records', type_='foreignkey')
    op.drop_column('attendance_records', 'session_id')
    op.drop_table('attendance_sessions')
