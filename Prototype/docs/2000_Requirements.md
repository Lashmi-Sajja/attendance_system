# Prototype Requirements: Automated Facial Recognition Attendance System

This document outlines the functional and non-functional requirements for the prototype.

## 1. User Roles

1.  **Student**: An individual from the group of 47 students who uses the mobile app to mark their attendance and view their records.
2.  **Faculty**: An individual from the group of 2 faculty members responsible for class sessions and viewing attendance lists.

## 2. Functional Requirements

### FR1: User Management & Authentication
-   **FR1.1**: The system must be pre-populated with data for 47 students and 2 faculty members, including their full name, role, and facial embedding.
-   **FR1.2**: Users must be able to authenticate into the application by performing a live facial scan.
-   **FR1.3**: The backend must identify the user by comparing their live facial embedding against the pre-populated database of embeddings.
-   **FR1.4**: Upon successful identification, the backend must issue a JWT session token that contains the user's ID and role.
-   **FR1.5**: All subsequent API calls must be authenticated using this JWT.

### FR2: Timetable & Scheduling
-   **FR2.1**: The system must support a predefined timetable that links a `class` (subject), a `faculty` member, and the group of `students` to a specific day and period.
-   **FR2.2**: Attendance records must be associated with a specific student and a specific timetable session on a given date.

### FR3: Automated Attendance Workflow (Student-initiated)
-   **FR3.1**: The mobile app must allow a logged-in student to start the attendance process for a class session defined in their timetable.
-   **FR3.2**: The app must perform a live facial scan of the assigned faculty member to verify presence.
-   **FR3.3**: Following a successful faculty scan, the app must redirect the student to a new screen for a self-scan to verify their identity.
-   **FR3.4**: On successful completion of both scans, the system shall automatically mark the student as "Present".

### FR4: Attendance Viewing
-   **FR4.1 (Faculty)**: A logged-in faculty member must have an interface to select a date and class hour and see a list of all students marked "Present" for that session.
-   **FR4.2 (Student)**: A logged-in student must have an interface to view their own attendance history, organized by subject.

## 3. Non-Functional Requirements

### NFR1: System Performance
-   **NFR1.1**: The initial facial scan for login should be resolved quickly.
-   **NFR1.2**: The two-step verification process should be completed efficiently to avoid delays in the classroom.

### NFR2: Technology Stack
-   **NFR2.1**: The frontend web application must be developed using **HTML, CSS, and JavaScript**.
-   **NFR2.2**: The backend services must be developed using **Python**.
-   **NFR2.3**: The database must be **PostgreSQL**.
-   **NFR2.4**: Session management must be handled by a custom JWT-based system, initiated by a facial scan.

### NFR3: Security & Privacy
-   **NFR3.1**: All biometric data must be handled securely, both in transit and at rest.
-   **NFR3.2**: The system's operation must be compliant with user consent agreements.

### NFR4: Usability & Accessibility
-   **NFR4.1**: The user login and attendance process should be simple and intuitive, with clear feedback at each step.
-   **NFR4.2**: The faculty and student interfaces for viewing attendance should be clear and easy to navigate.
-   **NFR4.3**: The web application should be a Progressive Web App (PWA), allowing users to add it to their home screen for an app-like experience.

### NFR5: Portability
-   **NFR5.1**: The application should be accessible and fully functional on all modern web browsers on both desktop and mobile devices.