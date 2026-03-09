"""add timetable v2 tables

Revision ID: a1f4e2d9c001
Revises: 7683cb7ed722
Create Date: 2026-03-09 06:12:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a1f4e2d9c001"
down_revision: Union[str, Sequence[str], None] = "7683cb7ed722"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "class_rooms",
        sa.Column("id", sa.UUID(), nullable=False, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("class_name", sa.String(), nullable=False),
        sa.Column("class_code", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("class_code"),
    )

    op.create_table(
        "timetable_entries",
        sa.Column("id", sa.UUID(), nullable=False, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("class_room_id", sa.UUID(), nullable=False),
        sa.Column("faculty_id", sa.UUID(), nullable=False),
        sa.Column(
            "day_of_week",
            sa.Enum(
                "monday",
                "tuesday",
                "wednesday",
                "thursday",
                "friday",
                "saturday",
                "sunday",
                name="dayofweek_v2",
            ),
            nullable=False,
        ),
        sa.Column("period_hour", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["class_room_id"], ["class_rooms.id"]),
        sa.ForeignKeyConstraint(["faculty_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("class_room_id", "day_of_week", "period_hour", name="uq_timetable_class_day_period"),
        sa.UniqueConstraint("faculty_id", "day_of_week", "period_hour", name="uq_timetable_faculty_day_period"),
    )


def downgrade() -> None:
    op.drop_table("timetable_entries")
    op.drop_table("class_rooms")
    op.execute("DROP TYPE IF EXISTS dayofweek_v2")
