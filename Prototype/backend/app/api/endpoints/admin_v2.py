# app/api/endpoints/admin_v2.py
"""
Admin-only endpoints. All routes require role='admin' in the JWT.

Endpoints:
  POST   /api/v2/admin/enroll-student
  POST   /api/v2/admin/enroll-faculty
  GET    /api/v2/admin/assignments
  POST   /api/v2/admin/assignments
  DELETE /api/v2/admin/assignments/{assign_id}
  GET    /api/v2/admin/subjects
  POST   /api/v2/admin/subjects
"""

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.security import require_admin
from app.services import face_service, admin_service

router = APIRouter()


# ---------------------------------------------------------------------------
# Student enrollment
# ---------------------------------------------------------------------------

@router.post("/enroll-student", status_code=status.HTTP_201_CREATED)
async def enroll_student(
    roll_no: str = Form(...),
    class_id: int = Form(...),
    student_name: Optional[str] = Form(None),
    image: UploadFile = File(...),
    _admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Enroll a new student. Extracts a 512-dim ArcFace embedding from the
    uploaded image and stores it alongside the roll number and class.
    """
    if image.content_type not in ("image/jpeg", "image/png"):
        raise HTTPException(status_code=400, detail="Image must be JPEG or PNG")

    image_bytes = await image.read()

    try:
        embedding = face_service.extract_embedding(image_bytes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        student = admin_service.enroll_student(db, roll_no.upper(), class_id, embedding, student_name)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))

    return {"message": "Student enrolled successfully", "student": student}


# ---------------------------------------------------------------------------
# Faculty enrollment
# ---------------------------------------------------------------------------

@router.post("/enroll-faculty", status_code=status.HTTP_201_CREATED)
async def enroll_faculty(
    department: str = Form(...),
    faculty_name: Optional[str] = Form(None),
    image: UploadFile = File(...),
    _admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Enroll a new faculty member. Extracts embedding from the uploaded image.
    """
    if image.content_type not in ("image/jpeg", "image/png"):
        raise HTTPException(status_code=400, detail="Image must be JPEG or PNG")

    image_bytes = await image.read()

    try:
        embedding = face_service.extract_embedding(image_bytes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    faculty = admin_service.enroll_faculty(db, department.upper(), embedding, faculty_name)
    return {"message": "Faculty enrolled successfully", "faculty": faculty}


# ---------------------------------------------------------------------------
# Assignments
# ---------------------------------------------------------------------------

class CreateAssignmentRequest(BaseModel):
    faculty_id: int
    subject_id: int
    class_id: int


@router.get("/assignments")
async def list_assignments(
    _admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """List all timetable assignments."""
    return {"assignments": admin_service.get_all_assignments(db)}


@router.post("/assignments", status_code=status.HTTP_201_CREATED)
async def create_assignment(
    body: CreateAssignmentRequest,
    _admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Create a faculty assignment (links faculty → subject → class)."""
    try:
        assignment = admin_service.create_assignment(
            db, body.faculty_id, body.subject_id, body.class_id
        )
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))

    return {"message": "Assignment created successfully", "assignment": assignment}


@router.delete("/assignments/{assign_id}")
async def delete_assignment(
    assign_id: int,
    _admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Delete a timetable assignment. Blocked if an active session exists."""
    try:
        deleted = admin_service.delete_assignment(db, assign_id)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))

    if not deleted:
        raise HTTPException(status_code=404, detail="Assignment not found")

    return {"message": "Assignment deleted successfully"}


# ---------------------------------------------------------------------------
# Subjects
# ---------------------------------------------------------------------------

class CreateSubjectRequest(BaseModel):
    subject_name: str


@router.get("/subjects")
async def list_subjects(
    _admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """List all subjects."""
    return {"subjects": admin_service.get_all_subjects(db)}


@router.post("/subjects", status_code=status.HTTP_201_CREATED)
async def create_subject(
    body: CreateSubjectRequest,
    _admin: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Create a new subject."""
    try:
        subject = admin_service.create_subject(db, body.subject_name)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))

    return {"message": "Subject created successfully", "subject": subject}
