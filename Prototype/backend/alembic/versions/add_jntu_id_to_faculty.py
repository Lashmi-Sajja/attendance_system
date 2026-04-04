"""Add jntu_id column to faculty table

Revision ID: add_jntu_id_faculty
Revises: fix_session_uniqueness
Create Date: 2026-04-04
"""
from alembic import op
import sqlalchemy as sa

revision = 'add_jntu_id_faculty'
down_revision = 'fix_session_uniqueness'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'faculty',
        sa.Column('jntu_id', sa.String(50), nullable=True, unique=True)
    )


def downgrade():
    op.drop_column('faculty', 'jntu_id')
