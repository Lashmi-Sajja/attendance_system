# Facial Recognition Workflow (On-Device)

This document explains the technical workflow for the on-device facial recognition architecture used in this project.

## 1. Overview

This project uses an **on-device** machine learning model. This means the web application performs the complex task of analyzing a face, and the backend only receives a mathematical representation of it (an "embedding"). This approach is chosen for its high performance, ability to work partially offline, and strong user privacy, as the user's facial images never leave their device.

The process is broken down into two distinct parts: a one-time **Enrollment** and the recurring **Verification**.

## 2. Key Components

-   **Web App (HTML/CSS/JavaScript)**:
    -   **WebRTC API**: To access the camera and capture video frames.
    -   **JavaScript Face Detection Library**: To find the location of a face in a camera frame (e.g., using a pre-trained TensorFlow.js model or similar).
    -   **Custom JavaScript/WebAssembly Model**: A pre-trained face recognition model that converts a face image into a vector embedding.
-   **Backend (Python)**:
    -   **PostgreSQL Database**: Contains a `users` table with a `face_embedding` column of type `vector`.
    -   **Vector Comparison Logic**: A function to calculate the distance between two vector embeddings.

---

## 3. Part 1: The Enrollment Process (One-Time Setup)

This is how the system learns and securely stores a representation of a user's face for the first time.

```mermaid
sequenceDiagram
    participant User
    participant WebApp
    participant PythonBackend
    participant PostgreSQL

    User->>+WebApp: Starts Enrollment Process
    WebApp->>WebApp: Activates camera, detects face using a JavaScript library
    WebApp->>WebApp: Runs face recognition model on face to generate "Master Embedding"
    WebApp->>+PythonBackend: POST /api/users/enroll-face (user_id, master_embedding)
    PythonBackend->>+PostgreSQL: UPDATE users SET face_embedding = [vector] WHERE id = user_id
    PostgreSQL-->>-PythonBackend: Success
    PythonBackend-->>-WebApp: { status: "Enrollment Complete" }
    WebApp-->>-User: Shows "Enrollment Successful" message
```

---

## 4. Part 2: The Verification Process (During Attendance)

This is the workflow used every time a user needs to be identified for attendance marking.

```mermaid
sequenceDiagram
    participant User
    participant WebApp
    participant PythonBackend
    participant PostgreSQL

    User->>+WebApp: Points camera at a face (faculty or self)
    WebApp->>WebApp: Detects face and generates "Live Embedding"
    WebApp->>+PythonBackend: POST /api/attendance/verify (live_embedding, user_to_verify_id)
    PythonBackend->>+PostgreSQL: SELECT face_embedding FROM users WHERE id = user_to_verify_id
    PostgreSQL-->>-PythonBackend: Return "Master Embedding"

    PythonBackend->>PythonBackend: Calculate distance between "Live" and "Master" embeddings
    
    alt Distance < Threshold
        PythonBackend-->>-WebApp: { verified: true }
    else
        PythonBackend-->>-WebApp: { verified: false, reason: "No match" }
    end
    WebApp-->>-User: Shows verification result
```

## 5. Vector Comparison Explained

To compare the "live" and "master" embeddings, the backend will use a distance metric. The most common one is **Cosine Similarity**.

-   **What it is:** It measures the cosine of the angle between two vectors.
-   **How it works:**
    -   If the vectors point in the exact same direction, the angle is 0° and the similarity is **1** (a perfect match).
    -   If the vectors are perpendicular, the angle is 90° and the similarity is **0** (no match).
    -   **In practice:** The backend will calculate this value and check if it is above a certain threshold (e.g., `> 0.85`) to confirm an identity match.