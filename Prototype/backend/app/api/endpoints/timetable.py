from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database import get_db
from app.schemas.user import User as UserSchema
from app.services import timetable_service

router = APIRouter()


def _as_entry_dict(entry):
    return {
        "id": str(entry.id),
        "class_room_id": str(entry.class_room_id),
        "faculty_id": str(entry.faculty_id),
        "day_of_week": entry.day_of_week.value,
        "period_hour": entry.period_hour,
    }


@router.post("/classes", status_code=status.HTTP_201_CREATED)
def create_class_room(
    class_name: str = Query(...),
    class_code: str = Query(...),
    current_user: UserSchema = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != "faculty":
        raise HTTPException(status_code=403, detail="Only faculty can create timetable classes.")
    class_room = timetable_service.create_class_room(db, class_name, class_code)
    return {"id": str(class_room.id), "class_name": class_room.class_name, "class_code": class_room.class_code}


@router.post("/entries", status_code=status.HTTP_201_CREATED)
def create_entry(
    class_room_id: str = Query(...),
    faculty_id: str = Query(...),
    day_of_week: str = Query(...),
    period_hour: int = Query(...),
    current_user: UserSchema = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != "faculty":
        raise HTTPException(status_code=403, detail="Only faculty can create timetable entries.")
    entry = timetable_service.create_timetable_entry(db, class_room_id, faculty_id, day_of_week, period_hour)
    return _as_entry_dict(entry)


@router.get("/daily", status_code=status.HTTP_200_OK)
def list_for_day(
    day_of_week: str = Query(...),
    current_user: UserSchema = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    entries = timetable_service.list_entries_for_day(db, day_of_week)
    return {
        "day_of_week": day_of_week.lower(),
        "entries": [_as_entry_dict(entry) for entry in entries],
    }


@router.get("/active", status_code=status.HTTP_200_OK)
def active_slot(
    current_user: UserSchema = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    entry = timetable_service.get_current_active_slot(db)
    return {
        "server_time": datetime.now().isoformat(),
        "active_entry": _as_entry_dict(entry) if entry else None,
    }
