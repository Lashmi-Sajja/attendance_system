from datetime import datetime
from uuid import UUID
from typing import List

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.timetable import ClassRoom, DayOfWeek, TimetableEntry
from app.models.user import User

VALID_PERIODS = {9, 10, 11, 13, 14, 15}


def create_class_room(db: Session, class_name: str, class_code: str) -> ClassRoom:
    existing = db.query(ClassRoom).filter(ClassRoom.class_code == class_code).first()
    if existing:
        raise HTTPException(status_code=409, detail="class_code already exists")

    class_room = ClassRoom(class_name=class_name, class_code=class_code)
    db.add(class_room)
    db.commit()
    db.refresh(class_room)
    return class_room


def create_timetable_entry(
    db: Session,
    class_room_id: UUID | str,
    faculty_id: UUID | str,
    day_of_week: str,
    period_hour: int,
) -> TimetableEntry:
    try:
        class_room_uuid = UUID(str(class_room_id))
        faculty_uuid = UUID(str(faculty_id))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID for class_room_id or faculty_id")

    if period_hour not in VALID_PERIODS:
        raise HTTPException(status_code=400, detail="Invalid period_hour")

    try:
        day_enum = DayOfWeek(day_of_week.lower())
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid day_of_week")

    class_room = db.query(ClassRoom).filter(ClassRoom.id == class_room_uuid).first()
    if not class_room:
        raise HTTPException(status_code=404, detail="class_room not found")

    faculty = db.query(User).filter(User.id == faculty_uuid).first()
    if not faculty or faculty.role != "faculty":
        raise HTTPException(status_code=404, detail="faculty not found")

    existing = db.query(TimetableEntry).filter(
        TimetableEntry.class_room_id == class_room_uuid,
        TimetableEntry.day_of_week == day_enum,
        TimetableEntry.period_hour == period_hour,
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="class already has an entry at this slot")

    faculty_conflict = db.query(TimetableEntry).filter(
        TimetableEntry.faculty_id == faculty_uuid,
        TimetableEntry.day_of_week == day_enum,
        TimetableEntry.period_hour == period_hour,
    ).first()
    if faculty_conflict:
        raise HTTPException(status_code=409, detail="faculty already assigned at this slot")

    entry = TimetableEntry(
        class_room_id=class_room_uuid,
        faculty_id=faculty_uuid,
        day_of_week=day_enum,
        period_hour=period_hour,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def list_entries_for_day(db: Session, day_of_week: str) -> List[TimetableEntry]:
    try:
        day_enum = DayOfWeek(day_of_week.lower())
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid day_of_week")
    return db.query(TimetableEntry).filter(TimetableEntry.day_of_week == day_enum).order_by(TimetableEntry.period_hour).all()


def get_current_active_slot(db: Session) -> TimetableEntry | None:
    now = datetime.now()
    day_name = now.strftime("%A").lower()
    hour = now.hour
    if hour not in VALID_PERIODS:
        return None
    try:
        day_enum = DayOfWeek(day_name)
    except ValueError:
        return None
    return db.query(TimetableEntry).filter(
        TimetableEntry.day_of_week == day_enum,
        TimetableEntry.period_hour == hour,
    ).first()
