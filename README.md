# Automated Facial Recognition Attendance System

This project is a functional prototype of a web-based, session-based attendance system that uses facial recognition for verification. It is designed as a Progressive Web App (PWA) for a seamless experience on both desktop and mobile devices.

## Deployed Application

You can access the live prototype [here](https://attendance-system-wingsai-prototype.netlify.app/).

## Core Workflow

The system is built around a session-based attendance model controlled by faculty members to ensure students are present in the class at the correct time.

1.  **Start Session**: A faculty member logs in and starts an "attendance session" for a specific class and period.
2.  **Student Login**: Students log in using facial recognition (passwordless authentication).
3.  **Select Active Session**: Students view and select from available active sessions on their dashboard.
4.  **Faculty Verification**: To mark attendance, the student scans the face of the faculty member who started the session. This single scan verifies the student is in the correct location and marks them present.
5.  **Attendance Marked**: Upon successful faculty scan, the student is marked as "Present" for that session.
6.  **Auto-Logout**: Students are automatically logged out after 30-40 minutes to prevent proxy attendance.
7.  **End Session**: The faculty member can end the session at any time, which prevents further attendance marking.

## Features

-   **Cross-Platform PWA**: Works on any modern browser and can be "installed" on a mobile device or desktop for an app-like experience.
-   **Client-Side Facial Recognition**: For enhanced privacy and performance, facial recognition processing and embedding generation happen entirely on the user's device using `face-api.js`. Raw image data is never sent to the server.
-   **Session-Based Control**: Faculty have full control over when attendance can be taken.
-   **Single-Step Verification**: Ensures student presence in the correct location via faculty face scan.
-   **Auto-Logout Security**: Students are automatically logged out after 30-40 minutes to prevent proxy attendance.
-   **Role-Based Dashboards**: Separate, tailored views for Students and Faculty.

## Technology Stack

-   **Backend**: Python with **FastAPI** for creating a high-performance API.
-   **Database**: **PostgreSQL** with the **`pgvector`** extension for efficient vector similarity searches (for face matching).
-   **ORM & Migrations**: **SQLAlchemy** and **Alembic**.
-   **Frontend**: **HTML, CSS, and vanilla JavaScript**.
-   **Facial Recognition (Client-Side)**: **`face-api.js`** built on TensorFlow.js.
-   **Authentication**: Passwordless, using **JWT tokens** issued upon a successful facial login.

## Architecture Diagram

```
+-----------------------------------------------------+
|              User's Device (Browser)                |
|                                                     |
|  +-----------------------------------------------+  |
|  |       Frontend - PWA (HTML, CSS, JS)          |  |
|  |                                               |  |
|  |  +-----------------------------------------+  |  |
|  |  |             face-api.js                 |  |  |
|  |  +-----------------------------------------+  |  |
|  +-----------------------------------------------+  |
+-----------------------------------------------------+
                 |
                 | REST API (HTTPS)
                 |
+-----------------------------------------------------+
|                       Server                        |
|                                                     |
|  +-----------------------------------------------+  |
|  |           Backend - FastAPI (Python)           |  |
|  +-----------------------------------------------+  |
+-----------------------------------------------------+
                 |
                 | SQL
                 |
+-----------------------------------------------------+
|                      Database                       |
|                                                     |
|  +-----------------------------------------------+  |
|  |          PostgreSQL + pgvector                |  |
|  +-----------------------------------------------+  |
+-----------------------------------------------------+
```

## Workflow Diagram

```mermaid
sequenceDiagram
    participant Student
    participant Faculty
    participant Frontend
    participant Backend

    Faculty->>Backend: Start Session
    Backend-->>Faculty: Session Started

    Student->>Frontend: Login with Face
    Frontend->>Backend: Verify Student Face
    Backend-->>Frontend: Student Authenticated
    Frontend-->>Student: Show Dashboard

    Student->>Frontend: View Active Sessions
    Frontend->>Backend: Get Active Sessions
    Backend-->>Frontend: Active Session List
    Frontend-->>Student: Display Active Sessions

    Student->>Frontend: Select Session & Click "Mark Attendance"
    Frontend->>Student: Prompt for Faculty Scan
    Student->>Faculty: Scan Faculty's Face
    Faculty-->>Frontend: Capture Faculty Face Embedding

    Frontend->>Backend: Verify Faculty & Mark Attendance
    Backend-->>Frontend: Attendance Marked Successfully
    Frontend-->>Student: Confirmation

    Note over Student,Frontend: Auto-logout after 30-40 minutes

    Faculty->>Backend: End Session
    Backend-->>Faculty: Session Ended
```

---

## Setup and Local Development

Follow these steps to run the project on your local machine.

### Prerequisites

-   Git
-   Python 3.8+ and `pip`
-   PostgreSQL server with the `pgvector` extension enabled.

### 1. Clone the Repository

```bash
git clone https://repo.we4shakthi.in/wingsai/team_3_attendance_system.git
cd team_3_attendance_system
```

### 2. Backend Setup

1.  **Navigate to the backend directory:**
    ```bash
    cd Prototype/backend
    ```

2.  **Create and activate a virtual environment:**
    ```bash
    # For Unix/macOS
    python3 -m venv venv
    source venv/bin/activate

    # For Windows
    python -m venv venv
    .\venv\Scripts\activate
    ```

3.  **Install Python dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure Environment Variables:**
    Create a `.env` file by copying the example:
    ```bash
    cp .env.example .env
    ```
    Now, edit the `.env` file and set your database connection string and a JWT secret:
    ```
    DATABASE_URL=postgresql://YOUR_DB_USER:YOUR_DB_PASSWORD@localhost:5432/attendance_db
    JWT_SECRET=a-very-strong-and-long-random-secret-key-please-change-me
    ```
    > **Note:** Generate a secure secret key. You can use Python to generate one:
    > `python -c 'import secrets; print(secrets.token_hex(32))'`

5.  **Run Database Migrations:**
    Apply all database schema changes with Alembic:
    ```bash
    alembic upgrade head
    ```

6.  **Start the Backend Server:**
    ```bash
    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
    ```
    The backend API will now be running at `http://localhost:8000`.

### 3. Frontend Setup

1.  **Modify API URL for Local Development:**
    Open the main JavaScript file: `Prototype/frontend/static/script.js`.
    Find the `API_BASE_URL` constant and change it to your local backend URL:
    ```javascript
    // Change this line for local development
    const API_BASE_URL = 'http://localhost:8000';
    ```

2.  **Navigate to the frontend directory:**
    Open a **new terminal window** and go to:
    ```bash
    cd Prototype/frontend
    ```

3.  **Start the Frontend Server:**
    Serve the frontend files using Python's built-in HTTP server:
    ```bash
    python -m http.server 8080
    ```
    The frontend will now be accessible at `http://localhost:8080`.

### 4. Access the Application

-   Open your web browser and navigate to **`http://localhost:8080`**.
-   You will be redirected to the login page.
-   To use the application, you must first enroll users. You can do this via the interactive API documentation (Swagger UI) provided by FastAPI.
    -   Go to `http://localhost:8000/docs`.
    -   Use the `/api/admin/enroll-user` endpoint to create new student and faculty users. You will need image files for this step.
-   Once users are enrolled, you can log in with their faces via the main application.
