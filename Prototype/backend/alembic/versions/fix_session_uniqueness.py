"""Replace unique_active_session full constraint with partial index (active only)

Revision ID: fix_session_uniqueness
Revises: add_is_admin
Create Date: 2026-04-04

Why: The old UNIQUE (assign_id, session_date) prevented more than one session per
assignment per day. After ending session 1 and starting session 2 on the same day,
the INSERT conflicted and the code fell into a reactivation path that did NOT
increment total_sessions — so total_sessions stayed at 1 no matter how many
sessions were held.

Fix: Drop the full unique constraint; add a partial unique index that only prevents
two *active* sessions for the same assignment on the same day. This allows multiple
sessions per day while still preventing concurrent duplicates.
"""
from alembic import op

revision = 'fix_session_uniqueness'
down_revision = 'add_is_admin'
branch_labels = None
depends_on = None


def upgrade():
    # Drop the constraint that blocked multiple sessions per day
    op.drop_constraint('unique_active_session', 'active_sessions', type_='unique')

    # Add partial unique index — only one ACTIVE session per assignment per day
    op.execute("""
        CREATE UNIQUE INDEX uq_active_session_per_day
        ON active_sessions (assign_id, session_date)
        WHERE is_active = TRUE
    """)


def downgrade():
    op.execute("DROP INDEX IF EXISTS uq_active_session_per_day")
    op.create_unique_constraint(
        'unique_active_session', 'active_sessions', ['assign_id', 'session_date']
    )
