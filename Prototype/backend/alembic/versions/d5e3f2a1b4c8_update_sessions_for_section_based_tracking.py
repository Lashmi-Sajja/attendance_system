"""update sessions for section based tracking

Revision ID: d5e3f2a1b4c8
Revises: c2f4e8a91d33
Create Date: 2026-03-12 10:35:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "d5e3f2a1b4c8"
down_revision: Union[str, None] = "c2f4e8a91d33"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    
    session_cols = {col["name"] for col in inspector.get_columns("attendance_sessions")}
    
    # Add new columns
    if "section_id" not in session_cols:
        op.add_column("attendance_sessions", sa.Column("section_id", sa.UUID(), nullable=True))
    if "class_id" not in session_cols:
        op.add_column("attendance_sessions", sa.Column("class_id", sa.UUID(), nullable=True))
    if "timetable_id" not in session_cols:
        op.add_column("attendance_sessions", sa.Column("timetable_id", sa.UUID(), nullable=True))
    if "is_substitution" not in session_cols:
        op.add_column("attendance_sessions", sa.Column("is_substitution", sa.Boolean(), server_default="false"))
    if "original_faculty_id" not in session_cols:
        op.add_column("attendance_sessions", sa.Column("original_faculty_id", sa.UUID(), nullable=True))
    
    # Add foreign key for section_id
    session_fks = {fk["name"] for fk in inspector.get_foreign_keys("attendance_sessions")}
    if "fk_attendance_sessions_section" not in session_fks:
        op.create_foreign_key(
            "fk_attendance_sessions_section",
            "attendance_sessions",
            "sections",
            ["section_id"],
            ["id"],
        )
    
    # Drop old unique constraint if exists
    session_uqs = {uq["name"] for uq in inspector.get_unique_constraints("attendance_sessions")}
    if "unique_session" in session_uqs:
        op.drop_constraint("unique_session", "attendance_sessions", type_="unique")
    
    # Add new unique constraint
    if "unique_section_session" not in session_uqs:
        op.create_unique_constraint(
            "unique_section_session",
            "attendance_sessions",
            ["section_id", "session_date", "period_hour"],
        )
    
    # Make class_name nullable (for backward compatibility)
    if "class_name" in session_cols:
        op.alter_column("attendance_sessions", "class_name", nullable=True)


def downgrade() -> None:
    op.drop_constraint("unique_section_session", "attendance_sessions", type_="unique")
    op.create_unique_constraint(
        "unique_session",
        "attendance_sessions",
        ["faculty_id", "session_date", "period_hour"],
    )
    op.drop_constraint("fk_attendance_sessions_section", "attendance_sessions", type_="foreignkey")
    op.drop_column("attendance_sessions", "original_faculty_id")
    op.drop_column("attendance_sessions", "is_substitution")
    op.drop_column("attendance_sessions", "timetable_id")
    op.drop_column("attendance_sessions", "class_id")
    op.drop_column("attendance_sessions", "section_id")
    op.alter_column("attendance_sessions", "class_name", nullable=False)
