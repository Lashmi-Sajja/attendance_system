# Frontend Facial Recognition Implementation Guide

This document details the implementation of client-side (on-device) facial recognition for generating face embeddings in the PWA, as a prerequisite for sending them to the backend for login and verification. This approach enhances performance and user privacy by keeping image processing local.

## 1. Overview

As per the `6000_Facial_Recognition_Workflow.md`, the system is designed with an **on-device** machine learning model. This means that raw facial images never leave the user's device for embedding generation. Instead, the web application itself processes the video stream from the camera, detects faces, extracts the facial features, and computes a numerical representation (a "face embedding"). Only this numerical embedding (a list of 128 float values) is then sent to the backend for comparison against stored embeddings.

This architecture offers several advantages:
*   **Performance**: Reduces network latency and server load.
*   **Privacy**: Raw biometric data (images) remains on the user's device.
*   **Offline Capability (Partial)**: While API calls still require network, the initial processing can be more robust.

## 2. Choosing a JavaScript Library: `face-api.js`

For robust and relatively easy-to-implement client-side facial recognition in JavaScript, `face-api.js` is an excellent choice. It's built on top of TensorFlow.js and provides pre-trained models for:
*   **Face Detection**: Locating faces in an image or video stream.
*   **Face Landmark Detection**: Identifying key facial features (eyes, nose, mouth).
*   **Face Recognition**: Generating a fixed-size numerical descriptor (embedding) for a detected face.

**Why `face-api.js`?**
*   **Ease of Use**: Abstracts away much of the complexity of TensorFlow.js.
*   **Comprehensive Features**: Offers all necessary functionalities for this project (detection, recognition).
*   **Good Performance**: Optimized for web environments, including mobile browsers.
*   **Active Development**: Well-maintained with good community support.

## 3. Detailed Implementation Steps

The following steps outline how to integrate `face-api.js` and implement face embedding generation in your PWA.

### Step 3.1: Include `face-api.js` and Load Models

First, you need to include the `face-api.js` library in your HTML file (e.g., `login.html`, `mark_attendance_faculty_scan.html`) and load the necessary machine learning models.

**a. Include the Library (CDN or npm)**

Add this to your HTML `<head>` or before your main script tag:

```html
<!-- Via CDN -->
<script defer src="https://cdn.jsdelivr.net/npm/face-api.js@0.22.2/dist/face-api.min.js"></script>
```

If you prefer using npm:
1.  Install: `npm install face-api.js`
2.  Import in your JavaScript: `import * as faceapi from 'face-api.js';` (and use a bundler like Webpack/Rollup). For this project's simple structure, CDN is easier.

**b. Load Models**

The models are typically hosted, or you can host them locally. For `face-api.js`, you'll need the `tinyFaceDetector` (for fast face detection), `faceLandmark68Net` (for aligning faces), and `faceRecognitionNet` (for generating embeddings).

In your JavaScript (`static/script.js` or a specific page script):

```javascript
const MODEL_URL = '/static/models'; // Assuming you place models in /frontend/static/models

async function loadFaceApiModels() {
    await faceapi.nets.tinyFaceDetector.loadFromUri(MODEL_URL);
    await faceapi.nets.faceLandmark68Net.loadFromUri(MODEL_URL);
    await faceapi.nets.faceRecognitionNet.loadFromUri(MODEL_URL);
    console.log('Face-API models loaded!');
}

// Call this function when the page loads or before camera access
loadFaceApiModels();
```

**Note on Models Directory:** You'll need to download the `face-api.js` model weights and place them in a directory like `Prototype/frontend/static/models`. The required files typically include `.json` and `.bin` files for each model (e.g., `tiny_face_detector_model-weights_manifest.json`, `tiny_face_detector_model.weights`, etc.).

### Step 3.2: Accessing the Camera Stream (`getUserMedia`)

This part is already outlined in `static/script.js`, but it's crucial for the face detection. Ensure your application is served over HTTPS (e.g., using `ngrok` for local development) as `getUserMedia` requires a secure context.

```javascript
const video = document.getElementById('video');

async function startCamera() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: true });
        video.srcObject = stream;
        video.onloadedmetadata = () => {
            video.play();
        };
    } catch (err) {
        console.error("Error accessing the camera: ", err);
        // Display an error message to the user
        document.getElementById('message').innerText = 'Camera access denied or failed.';
    }
}

// Call startCamera when the relevant page loads
if (video) {
    startCamera();
}
```

### Step 3.3: Capturing a Frame and Generating Embedding

Once the video stream is playing, you can capture frames and process them.

```javascript
const video = document.getElementById('video');
const canvas = document.getElementById('canvas');
const messageElement = document.getElementById('message');
let displaySize; // To store video dimensions for face-api.js

video.addEventListener('play', () => {
    // Set canvas dimensions to match video
    displaySize = { width: video.videoWidth, height: video.videoHeight };
    faceapi.matchDimensions(canvas, displaySize);

    // Optional: Draw video frames to canvas continuously if you want to show detections
    // Or just grab a single frame on demand for embedding generation.
});

async function getFaceEmbedding() {
    if (!video.srcObject) {
        messageElement.innerText = 'Camera not active. Please start camera.';
        return null;
    }
    if (!faceapi.nets.tinyFaceDetector.isLoaded) {
        messageElement.innerText = 'Face detection models not loaded yet.';
        return null;
    }

    // Process a single frame for embedding
    const detections = await faceapi.detectSingleFace(
        video,
        new faceapi.TinyFaceDetectorOptions()
    ).withFaceLandmarks().withFaceDescriptor(); // .withFaceDescriptor() gives the 128-dim embedding

    if (detections) {
        // The descriptor is a Float32Array, convert it to a regular Array for JSON serialization
        return Array.from(detections.descriptor);
    } else {
        messageElement.innerText = 'No face detected. Please ensure your face is clearly visible.';
        return null;
    }
}
```

### Step 3.4: Sending the Embedding to the Backend

After generating the face embedding (a `List[float]` in Python, `Array<number>` in JavaScript), you can send it to the appropriate backend endpoint using the `fetch` API.

**a. Login Endpoint (`POST /api/auth/login-with-face`)**

This endpoint expects a `face_embedding` in the request body.

```javascript
async function loginUser() {
    messageElement.innerText = 'Attempting to log in...';
    const faceEmbedding = await getFaceEmbedding();

    if (!faceEmbedding) {
        return; // No face detected or models not loaded
    }

    const serverIp = getServerIp(); // Assuming this function exists (from static/script.js)
    if (!serverIp) {
        messageElement.innerText = 'Server IP not set. Please go back to the home page.';
        return;
    }

    try {
        const response = await fetch(`http://${serverIp}:8000/api/auth/login-with-face`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ face_embedding: faceEmbedding }),
        });

        const data = await response.json();

        if (response.ok) {
            localStorage.setItem('access_token', data.access_token);
            // Assuming the backend also returns user role with login
            // For now, let's hardcode for redirection or get it from a /users/me call
            // Or ideally, the token's payload should contain the role.
            // For now, using mock redirection as per existing frontend code.
            messageElement.innerText = 'Login successful!';
            const userType = 'student'; // Placeholder, replace with actual role from backend
            if (userType === 'student') {
                window.location.href = 'student_dashboard.html';
            } else if (userType === 'faculty') {
                window.location.href = 'faculty_dashboard.html';
            }
        } else {
            messageElement.innerText = `Login failed: ${data.detail || 'Unknown error'}`;
            console.error('Login failed:', data);
        }
    } catch (error) {
        messageElement.innerText = 'Network error or server unreachable.';
        console.error('Fetch error:', error);
    }
}

// Attach this to the login button click
document.getElementById('login-button').addEventListener('click', loginUser);
```

**b. Verification Endpoints (`POST /api/attendance/verify-faculty`, `POST /api/attendance/verify-student`)**

These endpoints also expect a `live_embedding` in the request body and require a JWT token for authorization.

```javascript
async function verifyFace(endpoint, successRedirect, failureMessage) {
    messageElement.innerText = 'Verifying face...';
    const faceEmbedding = await getFaceEmbedding();

    if (!faceEmbedding) {
        return;
    }

    const serverIp = getServerIp();
    const accessToken = getAccessToken();

    if (!serverIp || !accessToken) {
        messageElement.innerText = 'Authentication error. Please log in again.';
        return;
    }

    try {
        const response = await fetch(`http://${serverIp}:8000${endpoint}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${accessToken}`
            },
            body: JSON.stringify({ live_embedding: faceEmbedding }),
        });

        const data = await response.json();

        if (response.ok) {
            messageElement.innerText = 'Verification successful!';
            setTimeout(() => {
                window.location.href = successRedirect;
            }, 1000); // Short delay for user to see success message
        } else {
            messageElement.innerText = `${failureMessage}: ${data.detail || 'Unknown error'}`;
            console.error('Verification failed:', data);
        }
    } catch (error) {
        messageElement.innerText = 'Network error or server unreachable.';
        console.error('Fetch error:', error);
    }
}

// Example for faculty scan (in mark_attendance_faculty_scan.html)
document.getElementById('scan-faculty-button').addEventListener('click', () => {
    verifyFace('/api/attendance/verify-faculty', 'mark_attendance_student_scan.html', 'Faculty verification failed');
});

// Example for student scan (in mark_attendance_student_scan.html)
document.getElementById('scan-student-button').addEventListener('click', () => {
    verifyFace('/api/attendance/verify-student', 'student_dashboard.html', 'Student verification failed');
});
```

### Step 3.5: User Enrollment (`POST /api/admin/enroll-user`)

The admin endpoint for user enrollment (`/api/admin/enroll-user`) expects a `file` (image) and form fields, not a pre-generated embedding. This means for administrative enrollment, the image itself is sent to the backend, and the backend generates the embedding. The frontend could, however, generate embeddings for admin enrollment as well, requiring a change in the backend API to accept an embedding directly rather than an image file for this specific endpoint. For consistency with the current backend, the image should be sent.

If you decide to modify the backend to accept an embedding for admin enrollment, you would use a similar `fetch` call as above, but with the specific admin endpoint and potentially an `admin_key` in the body.

## 4. Considerations and Best Practices

*   **HTTPS for Camera Access**: Always serve your PWA over HTTPS during development and production. `getUserMedia` will not work on insecure origins. Use `ngrok` for local HTTPS testing.
*   **Performance Optimization**:
    *   **Interval Processing**: Don't process every video frame. Instead, process frames at a lower rate (e.g., every 500ms or 1 second) to reduce CPU usage and improve battery life on mobile devices.
    *   **Resizing**: Resize video frames before processing them with `face-api.js` if full resolution is not necessary for embedding generation.
    *   **Display Feedback**: Show loading spinners or messages while models are loading or during face processing.
*   **Error Handling**: Implement robust error handling for camera access, model loading failures, no-face-detected scenarios, and API communication errors. Provide clear, user-friendly messages.
*   **Multiple Faces**: The current `getFaceEmbedding` function assumes a single face. For scenarios with multiple people, you'd need `faceapi.detectAllFaces` and logic to select the most prominent face or specific faces (e.g., in a classroom setting where multiple students might be in view).
*   **Embedding Dimension**: Ensure the `face-api.js` model you use outputs a 128-dimensional embedding, as the backend's `pgvector` column is configured for `VECTOR(128)`. `face-api.js`'s default `faceRecognitionNet` provides this.
*   **User Interface**: Design clear UI/UX for the scanning process, guiding the user on how to position their face, providing real-time feedback, and indicating success or failure.

By following these steps, you can successfully implement client-side face embedding generation and integrate it with your backend services, making your PWA fully functional for facial recognition.
