# Prototype: Automated Facial Recognition Attendance System

## 1. Project Objective

To create a functional prototype of an automated attendance system for a targeted classroom environment. The prototype will serve a specific group of **47 students** and **2 faculty members**. The system will leverage a mobile application to verify both student identity and their presence in the classroom using a two-step facial recognition process.

## 2. Technology Stack

-   **Frontend (Web)**: HTML, CSS, JavaScript
-   **Backend**: Python
-   **Database**: PostgreSQL
-   **Authentication**: Custom JWT (JSON Web Token)

## 3. Attendance Structure & Scheduling

-   The system will operate based on a predefined class timetable, structured with periods (e.g., `hour1`, `hour2`).
-   Student attendance will be recorded for each specific class session on a given date.

## 4. Core Attendance Workflow (Automated)

The primary method for marking attendance is a two-step verification process performed by each student on their personal mobile device.

1.  **Presence Verification (Faculty Scan)**:
    -   To initiate the attendance process, the student uses the mobile app to perform a live facial recognition scan of the faculty member present in the classroom.
    -   A successful match verifies the student is in the correct class session.

2.  **Identity Verification (Student Scan)**:
    -   Immediately after a successful faculty scan, the application redirects to a new page where the student is prompted to perform a live facial recognition scan of their own face.
    -   The system matches this scan against the student's pre-enrolled facial data to confirm their identity.

3.  **Marking Attendance**:
    -   Upon the successful completion of both scans, the system automatically marks the student as "Present" for that specific class hour.

## 5. User Viewing Capabilities

-   **Faculty View**: Faculty members can open the application, select a specific date and class hour, and view a list of all students who have successfully marked their attendance for that session.
-   **Student View**: Students can log in to view their own attendance records, organized on a subject-wise basis.

## 6. Foundational Assumptions

-   **Biometric Data**: The system will be pre-populated with the facial data for the 47 students and 2 faculty members.
-   **User Consent**: It is assumed that informed consent for the use of biometric data has been obtained from all users in the prototype group.
-   **Authentication**: Users will authenticate into the system using a primary facial scan, which identifies them and grants access.