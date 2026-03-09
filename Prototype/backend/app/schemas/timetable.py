from pydantic import BaseModel
from uuid import UUID
from typing import List


class ClassRoomCreate(BaseModel):
    class_name: str
    class_code: str


class ClassRoomResponse(BaseModel):
    id: UUID
    class_name: str
    class_code: str

    class Config:
        from_attributes = True


class TimetableEntryCreate(BaseModel):
    class_room_id: UUID
    faculty_id: UUID
    day_of_week: str
    period_hour: int


class TimetableEntryResponse(BaseModel):
    id: UUID
    class_room_id: UUID
    faculty_id: UUID
    day_of_week: str
    period_hour: int


class TimetableDailyResponse(BaseModel):
    day_of_week: str
    entries: List[TimetableEntryResponse]
