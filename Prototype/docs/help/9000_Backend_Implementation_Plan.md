# Backend Implementation Plan (Python/FastAPI)

This document provides a detailed, step-by-step guide for building the backend application from scratch. All work should be done within the `Prototype/backend/` directory.

---

## **Part 1: Environment and Project Setup (Completed)**

### **Step 1.1: Set Up a Virtual Environment (Completed)**
### **Step 1.2: Create the Project Directory Structure (Completed)**
### **Step 1.3: Define and Install Dependencies (Completed)**
### **Step 1.4: Create and Configure `.env` File (Completed)**

---

## **Part 2: Database Connection & Migrations (Completed)**

### **Step 2.1: Implement Configuration Loading (Completed)**
### **Step 2.2: Implement the Database Connector (Completed)**
### **Step 2.3: Set Up Alembic for Migrations (Completed)**

---

## **Part 3: Define Data Models and Schemas (Completed)**

### **Step 3.1: Create Base and User Models (Completed)**
### **Step 3.2: Create First Database Migration (Completed)**
### **Step 3.3: Create Pydantic Schemas (Completed)**

---

## **Part 4: Implement Authentication & Application Logic (Completed)**

### **Step 4.1: Implement Security Core (Completed)**
### **Step 4.2: Implement Facial Login Service (Completed)**
### **Step 4.3: Create the Authentication API Endpoint (Completed)**
### **Step 4.4: Assemble in `main.py` (Completed)**

---

## **Part 5: Backend-Side Embedding Generation for User Enrollment**

This section outlines the temporary implementation for populating the user database with facial embeddings, given the frontend is not yet ready.

### **Step 5.1: Add `face_recognition` and `Pillow` Dependencies (Completed)**
### **Step 5.2: Implement Backend Embedding Generation Service (Completed)**
    *   File: `app/services/face_embedding_service.py`
### **Step 5.3: Modify `app/schemas/user.py` for `UserEnroll` Schema (Completed)**
### **Step 5.4: Create an Admin Endpoint for User Enrollment (Completed)**
    *   File: `app/api/endpoints/admin.py` with `POST /api/admin/enroll-user`
### **Step 5.5: Integrate Admin Router into `main.py` (Completed)**

---

## **Part 6: Running and Testing User Enrollment**

1.  **Ensure Server is Running**:
    ```bash
    cd Prototype/backend
    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
    ```
2.  **Access API Documentation**: Open `http://localhost:8000/docs` in your web browser.
3.  **Use the Enrollment Endpoint**:
    *   Navigate to the `admin` section and expand the `POST /api/admin/enroll-user` endpoint.
    *   Click "Try it out".
    *   Fill in `full_name`, `role` (e.g., "student" or "faculty"), and `admin_key` (e.g., "supersecretadminkey").
    *   For the `file` field, you will need to upload an image of a person's face.
    *   Click "Execute".

    *Expected behavior*: If successful, a new user will be created in the database with their generated facial embedding, and you will receive a `201 Created` response. If no face is detected, a `400 Bad Request` will be returned.

**To test the Facial Login (`/api/auth/login-with-face`):**
After successfully enrolling a user, use the *same image* to generate its embedding (you would typically do this on the mobile app, but for now, you can generate it again via a script if needed). Use that embedding to call `POST /api/auth/login-with-face`. If the similarity threshold is met, you should receive a JWT.

---

## **Part 7: Next Steps**

The next logical steps would be to implement the `Student` and `Faculty` profile models, and the API endpoints for attendance marking and viewing, as outlined in **Phase 2: Parallel Feature Development** of the original work breakdown plan.
