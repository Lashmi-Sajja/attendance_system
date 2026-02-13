# Prototype System Architecture

This document describes the architecture of the Automated Facial Recognition Attendance System prototype. The architecture is a Client-Server model tailored for the prototype's specific workflow.

## 1. Architectural Overview

The system is composed of three primary components:

1.  **Web Client (HTML/CSS/JavaScript)**: The user-facing application used by students and faculty, built as a Progressive Web App (PWA). It initiates login via a facial scan, captures images for verification, and displays attendance data.
2.  **Backend Server (Python/FastAPI)**: The central server that contains all core business logic. It identifies users via facial embeddings, issues tokens, processes verification requests, and interacts with the database.
3.  **Persistence (PostgreSQL)**: The data layer, providing the PostgreSQL database for all records.

```mermaid
graph TD
    A[Web App (HTML/CSS/JavaScript)] -- HTTPS Request (REST API) --> B[Backend Server (Python)];
    B -- Fetches Data/Writes Records --> C[PostgreSQL Database];
    C -- Returns Data/Confirms Write --> B;
    B -- Returns Verification Result --> A;
```

## 2. Component Breakdown

### Web Client (HTML/CSS/JavaScript)

-   **UI Layer**: Built with standard HTML, styled with CSS, and interactive elements handled by JavaScript. It will provide a main screen with a "Scan to Login" button, the camera verification interfaces, and the data viewing screens.
-   **Auth Client**: Handles secure storage of the JWT session token in local storage or similar.
-   **WebRTC API**: Used to access the device camera for capturing facial images for both login and attendance verification.
-   **Fetch API/XMLHttpRequest**: A network client for making secure HTTPS requests to the Python backend.
-   **PWA Components**:
    -   **Web App Manifest**: A JSON file that defines the app's name, icons, and display mode, allowing it to be "installed" on a device's home screen.
    -   **Service Worker**: A JavaScript file that runs in the background, enabling potential offline functionality and providing a more resilient, app-like experience.

### Backend Server (Python)

-   **API Endpoints (FastAPI)**: Exposes RESTful API endpoints. Key endpoints for the prototype include:
    -   `POST /api/auth/login-with-face` (to identify a user from an embedding and get a JWT)
    -   `POST /api/attendance/verify-faculty`
    -   `POST /api/attendance/verify-student`
    -   `GET /api/attendance/student/me` (gets the logged-in student's data)
    -   `GET /api/attendance/faculty/view` (gets attendance list for the logged-in faculty)
-   **Facial Recognition Service**: An internal module with two primary functions:
    1.  **Identification (1-vs-N)**: To match an embedding against all users for login.
    2.  **Verification (1-vs-1)**: To match an embedding against a specific user for attendance marking.
-   **Business Logic**: Orchestrates the prototype's workflow, including identifying users, validating roles, executing the two-step verification, and recording attendance.

### PostgreSQL (Persistence Layer)

-   **PostgreSQL Database**: Houses the simplified relational schema for the prototype. See **`Prototype/5000_Database_Schema.md`** for the full definition. The Python backend will interact with it using an ORM like SQLAlchemy.

## 3. Login & Attendance Workflow (Sequence Diagram)

This sequence shows the updated process for a student logging in and then marking their attendance.

```mermaid
sequenceDiagram
    participant StudentApp
    participant PythonBackend
    participant PostgreSQL

    Note over StudentApp: User clicks "Scan to Login"
    StudentApp->>StudentApp: Capture face, generate "Login Embedding"
    StudentApp->>+PythonBackend: POST /api/auth/login-with-face (login_embedding)
    PythonBackend->>+PostgreSQL: Search all users for matching face_embedding
    PostgreSQL-->>-PythonBackend: Return matching User Profile (id, role, name)
    PythonBackend->>PythonBackend: Generate JWT for user
    PythonBackend-->>-StudentApp: { user_profile, session_token }

    Note over StudentApp: User is now logged in. Starts attendance for a class.
    StudentApp->>+PythonBackend: POST /verify-faculty (img, timetable_id)
    PythonBackend->>+PostgreSQL: Fetch faculty's face_embedding
    PostgreSQL-->>-PythonBackend: Return faculty embedding
    PythonBackend->>PythonBackend: Perform 1-vs-1 Face Match
    PythonBackend-->>-StudentApp: { success: true }

    Note over StudentApp: App redirects to self-scan page
    StudentApp->>+PythonBackend: POST /api/attendance/verify-student (img, student_id, timetable_id)
    PythonBackend->>+PostgreSQL: Fetch student's face_embedding
    PostgreSQL-->>-PythonBackend: Return student embedding
    PythonBackend->>PythonBackend: Perform 1-vs-1 Face Match
    Note over PythonBackend: If match is successful...
    PythonBackend->>+PostgreSQL: Write "Present" to attendance_records
    PostgreSQL-->>-PythonBackend: { write_success: true }
    PythonBackend-->>-StudentApp: { attendance_marked: true }
```