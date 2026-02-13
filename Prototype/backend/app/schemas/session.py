from pydantic import BaseModel
from datetime import date, datetime
from uuid import UUID

class SessionCreate(BaseModel):
    class_name: str
    period_hour: int

class SessionResponse(BaseModel):
    session_id: UUID
    faculty_id: UUID
    faculty_name: str
    class_name: str
    period_hour: int
    session_date: date
    started_at: datetime
    is_active: bool
    
    class Config:
        from_attributes = True

class SessionEnd(BaseModel):
    message: str
    total_students_present: int
