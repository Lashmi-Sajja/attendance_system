"""Add is_admin column to faculty table

Revision ID: add_is_admin
Revises: add_name_columns
Create Date: 2026-04-04
"""
from alembic import op
import sqlalchemy as sa

revision = 'add_is_admin'
down_revision = 'add_name_columns'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'faculty',
        sa.Column('is_admin', sa.Boolean(), nullable=False, server_default='false')
    )


def downgrade():
    op.drop_column('faculty', 'is_admin')
