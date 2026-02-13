# API Endpoints: Detailed Documentation

This document provides a detailed overview of all the API endpoints available in the Python FastAPI backend, including their functionality, request/response structures, and authorization requirements.

---

## 1. Core Endpoints (`app/main.py`)

### `GET /`
*   **Description**: Root endpoint providing a basic status message for the API.
*   **Authentication**: None
*   **Responses**:
    *   `200 OK`:
        ```json
        {
          "message": "Attendance System Backend"
        }
        ```

### `GET /users/me`
*   **Description**: Retrieves the profile information of the currently authenticated user.
*   **Authentication**: Required (JWT Token)
*   **Responses**:
    *   `200 OK`: Returns the authenticated user's details.
        ```json
        {
          "full_name": "string",
          "role": "student"
        }
        ```
    *   `401 Unauthorized`: If no valid JWT token is provided.

---

## 2. Authentication Endpoints (`app/api/endpoints/auth.py`)

### `POST /api/auth/login-with-face`
*   **Description**: Authenticates a user by comparing a live facial embedding against stored embeddings in the database. Upon successful identification, a JWT access token is issued.
*   **Authentication**: None (this is the login endpoint)
*   **Request Body**: `UserLogin` schema
    ```json
    {
      "face_embedding": [
        0.1,
        0.2,
        ... (128 float values)
      ]
    }
    ```
*   **Responses**:
    *   `200 OK`: Returns an access token and token type.
        ```json
        {
          "access_token": "string",
          "token_type": "bearer"
        }
        ```
    *   `401 Unauthorized`: If the face embedding does not match any registered user or falls below the similarity threshold.
    *   `422 Unprocessable Entity`: If the request body is invalid (e.g., `face_embedding` is not a list of 128 floats).

---

## 3. Admin Endpoints (`app/api/endpoints/admin.py`)

### `POST /api/admin/enroll-user`
*   **Description**: Allows an administrator to enroll a new user (student or faculty) by providing their details and an image file for facial embedding generation. Requires a valid admin key.
*   **Authentication**: Admin Key (passed as a form field)
*   **Request Body**: Form Data
    *   `full_name`: `string` (User's full name)
    *   `role`: `string` (User's role, e.g., "student" or "faculty")
    *   `file`: `UploadFile` (Image file of the user's face)
    *   `admin_key`: `string` (The pre-configured admin API key)
*   **Responses**:
    *   `201 Created`: Returns the newly created user's details.
        ```json
        {
          "full_name": "string",
          "role": "student",
          "id": "uuid"
        }
        ```
    *   `400 Bad Request`: If no face is detected in the provided image or the image is invalid.
    *   `403 Forbidden`: If an invalid admin key is provided.
    *   `409 Conflict`: If a user with the provided full_name already exists.
    *   `422 Unprocessable Entity`: If required form fields are missing or invalid.

### `GET /api/admin/user/{user_id}/embedding-status`
*   **Description**: Checks if a specific user has a facial embedding stored in the database. For administrative verification.
*   **Authentication**: None (for simplicity in prototype, but would be admin-protected in real app)
*   **Path Parameters**:
    *   `user_id`: `UUID` (The UUID of the user to check)
*   **Responses**:
    *   `200 OK`: Returns the user ID and a boolean indicating if an embedding exists.
        ```json
        {
          "user_id": "uuid",
          "has_embedding": true
        }
        ```
    *   `404 Not Found`: If the `user_id` does not correspond to any user in the database.
    *   `422 Unprocessable Entity`: If `user_id` is not a valid UUID.

---

## 4. Attendance Endpoints (`app/api/endpoints/attendance.py`)

All attendance endpoints (except `verify-faculty` initiation and `login-with-face`) require authentication via a JWT token.

### `POST /api/attendance/verify-faculty`
*   **Description**: Initiated by a logged-in student to verify the presence of the assigned faculty member for their current class session.
*   **Authentication**: Required (JWT Token, must be a 'student' role)
*   **Request Body**: `FaceVerificationRequest` schema
    ```json
    {
      "live_embedding": [
        0.1,
        0.2,
        ... (128 float values)
      ]
    }
    ```
*   **Responses**:
    *   `200 OK`: Faculty successfully verified.
        ```json
        {
          "message": "Faculty verified successfully! Proceed to self-scan."
        }
        ```
    *   `400 Bad Request`: If `live_embedding` is invalid.
    *   `401 Unauthorized`: If the faculty's face is not recognized or does not match the assigned faculty for the class.
    *   `403 Forbidden`: If the authenticated user is not a student.
    *   `404 Not Found`: If no active class is found for the student at the current time.
    *   `422 Unprocessable Entity`: If the request body is invalid.

### `POST /api/attendance/verify-student`
*   **Description**: Follows a successful faculty verification. Allows a logged-in student to self-scan their face to verify their identity and mark their attendance for the current class session.
*   **Authentication**: Required (JWT Token, must be a 'student' role)
*   **Request Body**: `FaceVerificationRequest` schema
    ```json
    {
      "live_embedding": [
        0.1,
        0.2,
        ... (128 float values)
      ]
    }
    ```
*   **Responses**:
    *   `201 Created`: Returns the newly created attendance record.
        ```json
        {
          "student_id": "uuid",
          "timetable_id": "uuid",
          "attendance_date": "2026-01-26",
          "status": "present",
          "id": 0,
          "created_at": "2026-01-26T15:00:00.000Z"
        }
        ```
    *   `400 Bad Request`: If `live_embedding` is invalid.
    *   `401 Unauthorized`: If the student's identity cannot be verified.
    *   `403 Forbidden`: If the authenticated user is not a student.
    *   `404 Not Found`: If no active class is found for the student at the current time.
    *   `409 Conflict`: If attendance has already been marked for the current session.
    *   `422 Unprocessable Entity`: If the request body is invalid.

### `GET /api/attendance/status`
*   **Description**: Retrieves the attendance status for the currently active class session for the authenticated student.
*   **Authentication**: Required (JWT Token, must be a 'student' role)
*   **Responses**:
    *   `200 OK`: Returns the attendance status.
        ```json
        {
          "status": "no_active_class",
          "message": "No active class found for this student at this time."
        }
        ```
        OR
        ```json
        {
          "status": "present",
          "record_id": 0,
          "message": "Attendance already marked."
        }
        ```
    *   `403 Forbidden`: If the authenticated user is not a student.

### `GET /api/attendance/student/me`
*   **Description**: Retrieves the complete attendance history for the authenticated student.
*   **Authentication**: Required (JWT Token, must be a 'student' role)
*   **Responses**:
    *   `200 OK`: Returns a list of the student's attendance records, including class and timetable details.
        ```json
        [
          {
            "student_id": "uuid",
            "timetable_id": "uuid",
            "attendance_date": "2026-01-26",
            "status": "present",
            "id": 0,
            "created_at": "2026-01-26T15:00:00.000Z",
            "timetable": {
              "id": "uuid",
              "class_id": "uuid",
              "faculty_id": "uuid",
              "day_of_week": "monday",
              "period": 9,
              "class_": {
                "id": "uuid",
                "class_name": "string",
                "class_code": "string"
              }
            }
          }
        ]
        ```
    *   `403 Forbidden`: If the authenticated user is not a student.

### `GET /api/attendance/student/cumulative`
*   **Description**: Retrieves the cumulative attendance report for the authenticated student, grouped by subject, including total classes held, attended, and percentage for each subject, as well as overall totals.
*   **Authentication**: Required (JWT Token, must be a 'student' role)
*   **Responses**:
    *   `200 OK`: Returns the cumulative attendance report.
        ```json
        {
          "details": [
            {
              "subject_name": "string",
              "held_classes": 0,
              "attended_classes": 0,
              "percentage": 0.0
            }
          ],
          "total_held": 0,
          "total_attended": 0,
          "overall_percentage": 0.0
        }
        ```
    *   `403 Forbidden`: If the authenticated user is not a student.

### `GET /api/attendance/faculty/view`
*   **Description**: Allows a faculty member to view the attendance records for a specific class on a given date.
*   **Authentication**: Required (JWT Token, must be a 'faculty' role)
*   **Query Parameters**:
    *   `class_id`: `UUID` (UUID of the class)
    *   `attendance_date`: `Date` (Date of the attendance in YYYY-MM-DD format)
*   **Responses**:
    *   `200 OK`: Returns a list of attendance records for the specified class and date, including student details.
        ```json
        [
          {
            "student_id": "uuid",
            "timetable_id": "uuid",
            "attendance_date": "2026-01-26",
            "status": "present",
            "id": 0,
            "created_at": "2026-01-26T15:00:00.000Z",
            "student": {
                "full_name": "string",
                "role": "student",
                "id": "uuid"
            },
            "timetable": {
              "id": "uuid",
              "class_id": "uuid",
              "faculty_id": "uuid",
              "day_of_week": "monday",
              "period": 9,
              "class_": {
                "id": "uuid",
                "class_name": "string",
                "class_code": "string"
              }
            }
          }
        ]
        ```
    *   `403 Forbidden`: If the authenticated user is not a faculty member.
    *   `422 Unprocessable Entity`: If `class_id` or `attendance_date` are missing or invalid.