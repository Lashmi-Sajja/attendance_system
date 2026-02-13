# PWA Setup Guide for Mobile Devices

This guide provides step-by-step instructions on how to set up and access the Attendance System Progressive Web App (PWA) on your mobile device.

## Prerequisites

Before you can set up the PWA on your phone, you need to ensure the backend server is running and accessible from your mobile device's network.

### 1. Backend Server Setup

Follow the existing backend documentation to get the FastAPI server running. Ensure it's accessible from your phone (e.g., by running it on a local network IP address your phone can reach).

*   **Refer to:** `Prototype/docs/help/9000_Backend_Implementation_Plan.md` and `Prototype/docs/help/Cloud_Database_Setup.md` for detailed instructions on setting up the backend, installing dependencies, and configuring the database.
*   **Start the backend server:**
    ```bash
    cd Prototype/backend
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    ```
    Note the IP address (e.g., `192.168.1.X`) and port (`8000`) where your backend is running.

### 2. Frontend Static File Server

The frontend of the PWA consists of static HTML, CSS, and JavaScript files. You need to serve these files using a simple HTTP server that is accessible from your mobile device.

*   **Start a simple Python HTTP server from the `Prototype/frontend` directory:**
    ```bash
    cd Prototype/frontend
    python -m http.server 8080
    ```
    This will serve the frontend files on port `8080`. Note the IP address (e.g., `192.168.1.X`) and port (`8080`) where your frontend is running.

## Accessing and Installing the PWA on Your Phone

Once both the backend and frontend servers are running, you can access the PWA from your mobile browser and add it to your home screen.

### Step 1: Connect Your Phone to the Network

Ensure your mobile phone is connected to the **same Wi-Fi network** as the computer running the backend and frontend servers.

### Step 2: Open the PWA in Your Mobile Browser

1.  On your phone, open a web browser (e.g., Chrome for Android, Safari for iOS).
2.  In the address bar, enter the IP address and port of your frontend server. For example:
    `http://192.168.1.X:8080/index.html` (replace `192.168.1.X` with your computer's actual IP address).

    You should see the "Welcome to the Attendance System" page.

### Step 3: Enter the Backend Server IP Address

1.  On the PWA's initial page, you will be prompted to enter the server IP address.
2.  Enter the IP address (e.g., `192.168.1.X`) of your **backend server** (the one running on port `8000`).
3.  Click "Set IP and Continue". This will store the backend IP in your browser's local storage and redirect you to the login page.

### Step 4: Add the PWA to Your Home Screen

#### For Android (using Chrome):

1.  While on the PWA page in Chrome, tap the **three-dot menu** in the top right corner.
2.  Select **"Add to Home screen"** (or "Install app").
3.  Confirm the app name (e.g., "Attendance System") and tap "Add".
4.  The PWA icon will now appear on your home screen, and you can launch it like a native app.

#### For iOS (using Safari):

1.  While on the PWA page in Safari, tap the **Share button** (the square with an arrow pointing upwards) at the bottom of the screen.
2.  Scroll down and select **"Add to Home Screen"**.
3.  Confirm the app name (e.g., "Attendance System") and tap "Add" in the top right corner.
4.  The PWA icon will now appear on your home screen, and you can launch it like a native app.

## Important Note

As noted in the project documentation and code review, the frontend's client-side facial recognition logic and interaction with the backend are currently **placeholder implementations**. While you can access and install the PWA, the actual face scanning and API calls to the backend's `/api/auth/login-with-face`, `/api/attendance/verify-faculty`, and `/api/attendance/verify-student` endpoints are not yet fully wired up to perform real-time image processing and send embeddings. The frontend currently uses mock redirection logic after button clicks.

Full functionality for facial recognition will require implementing a JavaScript face detection/embedding library on the client-side.