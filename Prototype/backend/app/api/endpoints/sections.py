from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.api.deps import get_db, get_current_user
from app.models.user import User

router = APIRouter()


@router.get("/sections")
def get_all_sections(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Get all sections for dropdown"""
    rows = db.execute(
        text(
            """
            SELECT 
                s.id,
                CONCAT(d.code, '-', s.section_code, '-', s.year_of_study) as section_name,
                d.name as department_name,
                s.year_of_study
            FROM sections s
            JOIN departments d ON s.department_id = d.id
            ORDER BY d.code, s.year_of_study, s.section_code
            """
        )
    ).fetchall()
    
    return [
        {
            "id": str(row.id),
            "section_name": row.section_name,
            "department_name": row.department_name,
            "year_of_study": row.year_of_study,
        }
        for row in rows
    ]


@router.get("/my-section")
def get_my_section(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Get current student's section"""
    if current_user.role != "student":
        raise HTTPException(status_code=403, detail="Only students can access this endpoint")
    
    row = db.execute(
        text(
            """
            SELECT 
                s.id,
                CONCAT(d.code, '-', s.section_code, '-', s.year_of_study) as section_name,
                d.name as department_name,
                s.year_of_study
            FROM student_profiles sp
            JOIN sections s ON sp.section_id = s.id
            JOIN departments d ON s.department_id = d.id
            WHERE sp.user_id = :user_id
            """
        ),
        {"user_id": current_user.id},
    ).fetchone()
    
    if not row:
        raise HTTPException(status_code=404, detail="Student profile not found")
    
    return {
        "id": str(row.id),
        "section_name": row.section_name,
        "department_name": row.department_name,
        "year_of_study": row.year_of_study,
    }
