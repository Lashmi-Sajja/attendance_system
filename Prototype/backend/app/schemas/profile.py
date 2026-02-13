from pydantic import BaseModel
import uuid

class StudentBase(BaseModel):
    user_id: uuid.UUID

class StudentCreate(StudentBase):
    pass

class Student(StudentBase):
    class Config:
        from_attributes = True

class FacultyBase(BaseModel):
    user_id: uuid.UUID

class FacultyCreate(FacultyBase):
    pass

class Faculty(FacultyBase):
    class Config:
        from_attributes = True
