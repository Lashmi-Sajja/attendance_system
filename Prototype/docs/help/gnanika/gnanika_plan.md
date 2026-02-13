# Slesha's Backend Implementation Plan

This document outlines the detailed step-by-step plan for Slesha's assigned tasks in Phase 2 of the backend development.

---

## **Phase 2, Task 2.3: Profile Models**

**Goal**: Define the SQLAlchemy models and Pydantic schemas for `Student` and `Faculty` profiles, linking them to the existing `users` table.

**Estimated Time**: 1-2 hours

### **Step 2.3.1: Review Database Schema**
*   **Action**: Carefully review `Prototype/docs/5000_Database_Schema.md` to understand the structure of the `faculty` and `students` tables, noting the foreign key relationship to the `users` table.

### **Step 2.3.2: Create SQLAlchemy Models**
*   **Action**: Create new SQLAlchemy models in `Prototype/backend/app/models/profile.py`.
    *   **`Student` Model**:
        *   Map to the `students` table.
        *   Define `user_id` as Primary Key and Foreign Key to `users.id`.
        *   Add a relationship to the `User` model.
    *   **`Faculty` Model**:
        *   Map to the `faculty` table.
        *   Define `user_id` as Primary Key and Foreign Key to `users.id`.
        *   Add a relationship to the `User` model.
*   **Files to Create/Modify**:
    *   `Prototype/backend/app/models/profile.py` (New file)
    *   `Prototype/backend/app/models/__init__.py` (Add import for `profile`)

### **Step 2.3.3: Create Pydantic Schemas**
*   **Action**: Create corresponding Pydantic schemas in `Prototype/backend/app/schemas/profile.py` for request and response validation.
    *   **`StudentBase`, `StudentCreate`, `Student` (for response)**: Include `user_id` and potentially other student-specific fields if added later. For now, it can just be `user_id`.
    *   **`FacultyBase`, `FacultyCreate`, `Faculty` (for response)**: Include `user_id` and potentially other faculty-specific fields if added later. For now, it can just be `user_id`.
    *   Ensure schemas handle UUIDs.
    *   Add `Config.from_attributes = True` for response schemas.
*   **Files to Create/Modify**:
    *   `Prototype/backend/app/schemas/profile.py` (New file)
    *   `Prototype/backend/app/schemas/__init__.py` (Add import for `profile`)

### **Step 2.3.4: Database Migration**
*   **Action**: After creating models, generate a new Alembic migration script to create these tables in the database.
    *   `cd Prototype/backend`
    *   `alembic revision --autogenerate -m "Create student and faculty profile tables"`
    *   Review the generated script for correctness.
    *   Apply the migration: `alembic upgrade head`
*   **Expected Outcome**: New tables (`students`, `faculty`) exist in the PostgreSQL database, linked to `users`.

---

## **Phase 2, Task 2.4: Data Viewing Endpoints**

**Goal**: Implement API endpoints for comprehensive attendance viewing for both students and faculty.

**Estimated Time**: 3-4 hours

### **Step 2.4.1: Implement `attendance_service.py` Functions**
*   **Action**: Add new functions to `Prototype/backend/app/services/attendance_service.py`:
    *   `get_student_attendance_history(db: Session, student_id: uuid.UUID) -> List[AttendanceRecord]`:
        *   Query `AttendanceRecord` to retrieve all attendance records for a given `student_id`.
        *   Potentially include related `Timetable` and `Class` information.
    *   `get_faculty_class_attendance(db: Session, faculty_id: uuid.UUID, class_id: uuid.UUID, attendance_date: date) -> List[AttendanceRecord]`:
        *   Query `AttendanceRecord` to retrieve attendance for a specific class taught by the faculty on a given date.
        *   Filter by `timetable.faculty_id`, `timetable.class_id`, and `attendance_date`.
        *   Include student details (e.g., name) from the `User` model.
*   **Files to Modify**:
    *   `Prototype/backend/app/services/attendance_service.py`

### **Step 2.4.2: Implement `GET /api/attendance/student/me` Endpoint**
*   **Action**: Create a `GET` endpoint in `Prototype/backend/app/api/endpoints/attendance.py` for students to view their attendance history.
    *   **Endpoint**: `/api/attendance/student/me`
    *   **Method**: `GET`
    *   **Input**: Authenticated `current_user` (which will be a student).
    *   **Logic**:
        *   Call `attendance_service.get_student_attendance_history` using `current_user.id`.
        *   Return a list of `AttendanceRecord` schemas, potentially enhanced with class details.
*   **Files to Modify**:
    *   `Prototype/backend/app/api/endpoints/attendance.py`

### **Step 2.4.3: Implement `GET /api/attendance/faculty/view` Endpoint**
*   **Action**: Create a `GET` endpoint in `Prototype/backend/app/api/endpoints/attendance.py` for faculty members to view class attendance.
    *   **Endpoint**: `/api/attendance/faculty/view`
    *   **Method**: `GET`
    *   **Input**: Authenticated `current_user` (which will be a faculty member), `class_id` (query parameter), `attendance_date` (query parameter).
    *   **Logic**:
        *   Validate that `current_user.role` is "faculty".
        *   Call `attendance_service.get_faculty_class_attendance` using `current_user.id`, `class_id`, and `attendance_date`.
        *   Return a list of `AttendanceRecord` schemas, potentially enhanced with student details.
*   **Files to Modify**:
    *   `Prototype/backend/app/api/endpoints/attendance.py`

---

## **Verification Steps (After completing all tasks):**

1.  **Ensure the backend server is running**:
    ```bash
    cd Prototype/backend
    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
    ```
2.  **Access API Documentation**: Open `http://localhost:8000/docs` in your web browser.
3.  **Enroll Dummy Faculty/Students**: If not already done, use the `/api/admin/enroll-user` endpoint to enroll at least one student and one faculty member (ensure to set their roles correctly).
4.  **Create Dummy Timetable/Attendance**: Use `create_dummy_timetable.py` or directly insert data to ensure some classes and attendance records exist for testing.
5.  **Test `GET /api/attendance/student/me`**:
    *   Log in as a student using `/api/auth/login-with-face` to get a JWT.
    *   Use the JWT to authorize requests to `/api/attendance/student/me`.
    *   Verify that the returned data accurately reflects the student's attendance history.
6.  **Test `GET /api/attendance/faculty/view`**:
    *   Log in as a faculty member using `/api/auth/login-with-face` to get a JWT.
    *   Use the JWT to authorize requests to `/api/attendance/faculty/view`.
    *   Provide a valid `class_id` and `attendance_date` (e.g., today's date if dummy attendance was created for today).
    *   Verify that the returned data lists the students present for that class.
7.  **Check Database**: Directly query the PostgreSQL database to confirm that the `students` and `faculty` tables were created correctly and that `AttendanceRecord` retrieval matches expectations.