# Localtunnel Setup Guide for Local HTTPS Testing

This guide provides detailed steps to set up Localtunnel on your system. This will allow you to securely expose your local frontend and backend servers over HTTPS, providing distinct public URLs for each, which is essential for camera access and secure communication.

## Prerequisites

*   Node.js and npm installed.
*   Your local frontend server running on `http://localhost:8080`.
*   Your local backend server running on `http://localhost:8000`.
*   Basic command-line familiarity.

## 1. Install `localtunnel`

Install `localtunnel` globally using npm:

```bash
npm install -g localtunnel
```

## 2. Expose your Services

You will run `localtunnel` for both your frontend and backend services in separate terminal windows.

### 2.1 Expose Frontend (Port 8080)

In a new terminal window, run:

```bash
lt --port 8080
```

Localtunnel will provide you with a public URL (e.g., `https://random-word-123.loca.lt`). This is your frontend's public URL. Keep this terminal open.

### 2.2 Expose Backend (Port 8000)

In another new terminal window, run:

```bash
lt --port 8000
```

Localtunnel will provide another public URL (e.g., `https://another-random-word-456.loca.lt`). This is your backend's public URL. Keep this terminal open.

## 3. Using the Tunnels

1.  **Ensure your Backend and Frontend local servers are running:**
    *   **Terminal 1 (Backend):**
        ```bash
        cd Prototype/backend
        uvicorn app.main:app --host 0.0.0.0 --port 8000
        ```
    *   **Terminal 2 (Frontend):**
        ```bash
        cd Prototype/frontend
        python3 -m http.server 8080
        ```
    *   Keep both terminals open.

2.  **Access your Frontend on your Phone:**
    *   In your phone's browser, go to the public URL provided by `localtunnel` for your frontend (from step 2.1).

3.  **Configure Frontend for Backend Communication:**
    *   When your frontend app prompts for the "Server IP", enter the **host part** of your **backend's Localtunnel URL** (e.g., `another-random-word-456.loca.lt`).
    *   The frontend `script.js` (which I reverted to HTTPS calls) will then correctly communicate with your backend over HTTPS.

This setup will provide you with distinct HTTPS URLs for both your frontend and backend, resolving the mixed content issues and enabling camera access.