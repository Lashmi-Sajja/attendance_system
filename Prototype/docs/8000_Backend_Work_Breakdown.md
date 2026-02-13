# Phased Backend Development Plan (Python/FastAPI)

This document outlines a phased development plan for the Python backend, designed for sequential, collaborative work.

---

## Phase 2: Parallel Feature Development

**Goal**: Build the core application features (attendance and data viewing) simultaneously.

### **Gnanika's Tasks & Files (Core Attendance Workflow) - COMPLETED**

#### **Task 2.1: Attendance & Class Models - COMPLETED**
*   **Action**: Defined the SQLAlchemy models and Pydantic schemas for `Class`, `Timetable`, and `AttendanceRecord`.
*   **Files**:
    *   `Prototype/backend/app/models/attendance.py`: SQLAlchemy models created and implemented.
    *   `Prototype/backend/app/schemas/attendance.py`: Pydantic schemas created and implemented.

#### **Task 2.2: Attendance Marking Endpoints - COMPLETED**
*   **Action**: Implemented the API endpoints for the two-step verification process, protected by the `get_current_user` dependency, including faculty and student verification.
*   **Files**:
    *   `Prototype/backend/app/api/endpoints/attendance.py`: FastAPI router for `/attendance/verify-faculty`, `/attendance/verify-student`, and `/attendance/status` implemented.
    *   `Prototype/backend/app/services/attendance_service.py`: Business logic for verifying users and creating records implemented (e.g., `get_active_timetable_entry_for_student`, `verify_faculty_presence`, `verify_student_identity_and_mark_attendance`, `get_attendance_status_for_student`).
    *   `Prototype/backend/app/services/face_recognition_service.py`: Not created as dedicated file; 1-vs-1 verification logic is leveraged from `user_service.py`.
*   **Files Modified**:
    *   `Prototype/backend/app/main.py`: `attendance` router included.

### **Slesha's Tasks & Files (Data Viewing & Profiles) - COMPLETED**

#### **Task 2.3: Profile Models - COMPLETED**
*   **Action**: Defined the SQLAlchemy models and Pydantic schemas for `Student` and `Faculty` profiles, linking them to the existing `users` table via foreign keys.
*   **Files**:
    *   `Prototype/backend/app/models/profile.py`: SQLAlchemy models created and implemented.
    *   `Prototype/backend/app/schemas/profile.py`: Pydantic schemas created and implemented.
*   **Files Modified**:
    *   `Prototype/backend/app/models/__init__.py`: Added import for `profile`.
    *   `Prototype/backend/app/models/user.py`: Added `student_profile` and `faculty_profile` relationships.
*   **Database Migration**: Alembic migration `Create student and faculty profile tables` generated and applied.

#### **Task 2.4: Data Viewing Endpoints - COMPLETED**
*   **Action**: Implemented API endpoints for comprehensive attendance viewing for both students and faculty.
*   **Files Modified**:
    *   `Prototype/backend/app/services/attendance_service.py`: Added `get_student_attendance_history` and `get_faculty_class_attendance` functions.
    *   `Prototype/backend/app/api/endpoints/attendance.py`: Added `GET` routes for `/attendance/student/me` and `/attendance/faculty/view`.

**Phase 2 Outcome**: All core API endpoints are implemented with their business logic and are protected by authentication. Profile models are defined and migrated.

---

## **Phase 3: Integration & Finalization - PENDING**

**Goal**: Ensure all features are correctly working together and are ready for the frontend team.

**Primary Owner**: **Team Collaboration**

### **Team Tasks - PENDING**
*   **Integration Testing**:
    *   Perform end-to-end tests: log in with face, enroll a user, try to view attendance as a student, then mark attendance, view faculty attendance.
    *   Use FastAPI's automatic docs (`/docs`) to test endpoints interactively.
*   **Code Review**:
    *   Review each other's code for consistency, especially in shared service and model files.
*   **Documentation**:
    *   Review the auto-generated API documentation and add descriptions where needed to ensure it is clear for the frontend team.

**Phase 3 Outcome**: A complete, cohesive, and tested Python/FastAPI backend API.