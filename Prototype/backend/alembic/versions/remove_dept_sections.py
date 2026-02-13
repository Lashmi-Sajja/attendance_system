"""remove departments and sections

Revision ID: remove_dept_sections
Revises: simplify_prototype
Create Date: 2026-02-10 21:03:00.000000

"""
from alembic import op

revision = 'remove_dept_sections'
down_revision = 'simplify_prototype'
branch_labels = None
depends_on = None


def upgrade():
    op.drop_table('sections')
    op.drop_table('departments')


def downgrade():
    pass
