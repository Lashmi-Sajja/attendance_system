"""add expected_end_time to sessions table

Revision ID: 45491193848d
Revises: 7683cb7ed722
Create Date: 2026-02-13 23:40:40.646756

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '45491193848d'
down_revision: Union[str, Sequence[str], None] = '7683cb7ed722'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('attendance_sessions', sa.Column('expected_end_time', sa.TIMESTAMP(timezone=True), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('attendance_sessions', 'expected_end_time')
