"""add academic structure and manual attendance controls

Revision ID: b7a1c3f9d201
Revises: 7683cb7ed722
Create Date: 2026-03-09 12:15:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "b7a1c3f9d201"
down_revision: Union[str, Sequence[str], None] = "scale_to_production"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table("departments"):
        op.create_table(
            "departments",
            sa.Column("id", sa.UUID(), nullable=False, server_default=sa.text("uuid_generate_v4()")),
            sa.Column("code", sa.String(length=16), nullable=False),
            sa.Column("name", sa.String(length=64), nullable=False),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("code"),
            sa.UniqueConstraint("name"),
        )

    if not inspector.has_table("sections"):
        op.create_table(
            "sections",
            sa.Column("id", sa.UUID(), nullable=False, server_default=sa.text("uuid_generate_v4()")),
            sa.Column("department_id", sa.UUID(), nullable=False),
            sa.Column("year_of_study", sa.Integer(), nullable=False),
            sa.Column("section_code", sa.String(length=32), nullable=False),
            sa.ForeignKeyConstraint(["department_id"], ["departments.id"]),
            sa.CheckConstraint("year_of_study IN (1, 2, 3, 4)", name="ck_sections_year"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("department_id", "year_of_study", "section_code", name="uq_section_unique"),
        )

    if not inspector.has_table("subjects"):
        op.create_table(
            "subjects",
            sa.Column("id", sa.UUID(), nullable=False, server_default=sa.text("uuid_generate_v4()")),
            sa.Column("subject_code", sa.String(length=32), nullable=False),
            sa.Column("subject_name", sa.String(length=128), nullable=False),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("subject_code"),
        )

    if not inspector.has_table("faculty_subject_allocations"):
        op.create_table(
            "faculty_subject_allocations",
            sa.Column("id", sa.UUID(), nullable=False, server_default=sa.text("uuid_generate_v4()")),
            sa.Column("faculty_id", sa.UUID(), nullable=False),
            sa.Column("subject_id", sa.UUID(), nullable=False),
            sa.Column("section_id", sa.UUID(), nullable=False),
            sa.Column("academic_term", sa.String(length=32), nullable=False),
            sa.ForeignKeyConstraint(["faculty_id"], ["users.id"]),
            sa.ForeignKeyConstraint(["section_id"], ["sections.id"]),
            sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "faculty_id",
                "subject_id",
                "section_id",
                "academic_term",
                name="uq_faculty_subject_section_term",
            ),
        )

    if not inspector.has_table("student_profiles"):
        op.create_table(
            "student_profiles",
            sa.Column("user_id", sa.UUID(), nullable=False),
            sa.Column("roll_no", sa.String(length=32), nullable=False),
            sa.Column("section_id", sa.UUID(), nullable=False),
            sa.ForeignKeyConstraint(["section_id"], ["sections.id"]),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
            sa.PrimaryKeyConstraint("user_id"),
            sa.UniqueConstraint("roll_no"),
        )

    session_columns = {col["name"] for col in inspector.get_columns("attendance_sessions")}
    if "allocation_id" not in session_columns:
        op.add_column("attendance_sessions", sa.Column("allocation_id", sa.UUID(), nullable=True))

    session_fks = {fk["name"] for fk in inspector.get_foreign_keys("attendance_sessions")}
    if "fk_attendance_session_allocation" not in session_fks:
        op.create_foreign_key(
            "fk_attendance_session_allocation",
            "attendance_sessions",
            "faculty_subject_allocations",
            ["allocation_id"],
            ["id"],
        )
    if "class_name" in session_columns:
        op.alter_column("attendance_sessions", "class_name", existing_type=sa.TEXT(), nullable=True)

    marked_mode_enum = sa.Enum("face", "manual", name="attendancemarkedmode")
    marked_mode_enum.create(op.get_bind(), checkfirst=True)
    attendance_columns = {col["name"] for col in inspector.get_columns("attendance_records")}
    if "marked_mode" not in attendance_columns:
        op.add_column(
            "attendance_records",
            sa.Column(
                "marked_mode",
                marked_mode_enum,
                nullable=False,
                server_default=sa.text("'face'"),
            ),
        )
    if "marked_by_faculty_id" not in attendance_columns:
        op.add_column(
            "attendance_records", sa.Column("marked_by_faculty_id", sa.UUID(), nullable=True)
        )
    attendance_fks = {fk["name"] for fk in inspector.get_foreign_keys("attendance_records")}
    if "fk_attendance_marked_by_faculty" not in attendance_fks:
        op.create_foreign_key(
            "fk_attendance_marked_by_faculty",
            "attendance_records",
            "users",
            ["marked_by_faculty_id"],
            ["id"],
        )
    attendance_uqs = {uq["name"] for uq in inspector.get_unique_constraints("attendance_records")}
    if "unique_student_session" not in attendance_uqs:
        op.create_unique_constraint(
            "unique_student_session", "attendance_records", ["student_id", "session_id"]
        )


def downgrade() -> None:
    op.drop_constraint("unique_student_session", "attendance_records", type_="unique")
    op.drop_constraint(
        "fk_attendance_marked_by_faculty", "attendance_records", type_="foreignkey"
    )
    op.drop_column("attendance_records", "marked_by_faculty_id")
    op.drop_column("attendance_records", "marked_mode")
    sa.Enum(name="attendancemarkedmode").drop(op.get_bind(), checkfirst=True)

    op.alter_column("attendance_sessions", "class_name", existing_type=sa.TEXT(), nullable=False)
    op.drop_constraint(
        "fk_attendance_session_allocation", "attendance_sessions", type_="foreignkey"
    )
    op.drop_column("attendance_sessions", "allocation_id")

    op.drop_table("student_profiles")
    op.drop_table("faculty_subject_allocations")
    op.drop_table("subjects")
    op.drop_table("sections")
    op.drop_table("departments")
