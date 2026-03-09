import enum
from sqlalchemy import Column, String, ForeignKey, Enum, Integer, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class DayOfWeek(enum.Enum):
    monday = "monday"
    tuesday = "tuesday"
    wednesday = "wednesday"
    thursday = "thursday"
    friday = "friday"
    saturday = "saturday"
    sunday = "sunday"


class ClassRoom(Base):
    __tablename__ = "class_rooms"
    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("uuid_generate_v4()"))
    class_name = Column(String, nullable=False)
    class_code = Column(String, nullable=False, unique=True)


class TimetableEntry(Base):
    __tablename__ = "timetable_entries"
    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("uuid_generate_v4()"))
    class_room_id = Column(UUID(as_uuid=True), ForeignKey("class_rooms.id"), nullable=False)
    faculty_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    day_of_week = Column(Enum(DayOfWeek, name="dayofweek_v2"), nullable=False)
    period_hour = Column(Integer, nullable=False)

    __table_args__ = (
        UniqueConstraint("class_room_id", "day_of_week", "period_hour", name="uq_timetable_class_day_period"),
        UniqueConstraint("faculty_id", "day_of_week", "period_hour", name="uq_timetable_faculty_day_period"),
    )
