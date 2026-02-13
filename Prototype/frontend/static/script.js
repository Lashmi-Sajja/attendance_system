// This file would contain the JavaScript for interacting with the camera and backend API.
console.log("script.js loaded.");

const MODEL_URL = './static/models'; // Assuming models are in /frontend/static/models

async function loadFaceApiModels() {
    try {
        await faceapi.nets.tinyFaceDetector.loadFromUri(MODEL_URL);
        await faceapi.nets.faceLandmark68Net.loadFromUri(MODEL_URL);
        await faceapi.nets.faceRecognitionNet.loadFromUri(MODEL_URL);
        console.log('Face-API models loaded!');
        return true;
    } catch (error) {
        console.error('Error loading Face-API models:', error);
        return false;
    }
}

let currentStream; // To store the current camera stream
let cameraFacingMode = 'user'; // 'user' for front camera, 'environment' for rear camera

// Function to stop the current camera stream
function stopCamera() {
    if (currentStream) {
        currentStream.getTracks().forEach(track => {
            track.stop();
        });
        currentStream = null;
    }
}

// Function to start the camera with a specific facing mode
async function startCamera(facingMode = 'user') {
    console.log(`startCamera called with facingMode: ${facingMode}`);
    stopCamera(); // Stop any existing camera stream
    cameraFacingMode = facingMode; // Update the global facing mode

            const video = document.getElementById('video');
            if (!video) {
                console.error("Video element not found.");
                return;
            }
    
            if (!navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) {
                console.error("navigator.mediaDevices not available. Camera access usually requires a secure context (HTTPS) or proper permissions.");
                alert("Camera access is not supported in this browser or context. Please ensure you are using HTTPS and have granted camera permissions.");
                return;
            }
    
            try {
                const devices = await navigator.mediaDevices.enumerateDevices();
                const videoDevices = devices.filter(device => device.kind === 'videoinput');
        let idealDeviceId;
        // Try to find a camera matching the facing mode
        for (const device of videoDevices) {
            // Check for label containing 'front' or 'back' (case-insensitive)
            const label = device.label.toLowerCase();
            if (facingMode === 'user' && (label.includes('front') || label.includes('face'))) {
                idealDeviceId = device.deviceId;
                break;
            } else if (facingMode === 'environment' && (label.includes('back') || label.includes('environment'))) {
                idealDeviceId = device.deviceId;
                break;
            }
        }
        
        // Fallback if ideal camera not found or if there's only one camera
        if (!idealDeviceId && videoDevices.length > 0) {
            // If we want 'user' and didn't find one, take the first available
            // If we want 'environment' and didn't find one, take the first available
            // This is a simplification; a more robust solution might try to guess
            // based on common patterns or just pick the opposite of 'user' if available.
            idealDeviceId = videoDevices[0].deviceId; 
            console.warn(`Ideal camera for facing mode '${facingMode}' not found, falling back to:`, videoDevices[0].label);
        } else if (!idealDeviceId && videoDevices.length === 0) {
            console.error("No video input devices found.");
            return;
        }


        const constraints = {
            video: {
                deviceId: idealDeviceId ? { exact: idealDeviceId } : undefined,
                facingMode: facingMode // Request 'user' or 'environment'
            }
        };

        const stream = await navigator.mediaDevices.getUserMedia(constraints);
        currentStream = stream;
        video.srcObject = stream;
        console.log(`Camera started with facing mode: ${facingMode}`);
    } catch (err) {
        console.error("Error accessing the camera: ", err);
        alert("Error accessing the camera. Please ensure camera permissions are granted.");
    }
}

let displaySize; // To store video dimensions for face-api.js

async function getFaceEmbedding() {
    const video = document.getElementById('video');
    const messageElement = document.getElementById('message');

    if (!video || !video.srcObject) {
        if (messageElement) messageElement.innerText = 'Camera not active. Please start camera.';
        console.error('Camera not active.');
        return null;
    }

    if (!faceapi.nets.tinyFaceDetector.isLoaded || !faceapi.nets.faceLandmark68Net.isLoaded || !faceapi.nets.faceRecognitionNet.isLoaded) {
        if (messageElement) messageElement.innerText = 'Face detection models not loaded yet. Please wait.';
        console.error('Face-API models not loaded.');
        return null;
    }

    // Ensure displaySize is set after video metadata is loaded
    if (!displaySize || displaySize.width === 0 || displaySize.height === 0) {
        displaySize = { width: video.videoWidth, height: video.videoHeight };
    }

    try {
        const detections = await faceapi.detectSingleFace(
            video,
            new faceapi.TinyFaceDetectorOptions({ 
                inputSize: 416,  // Higher resolution for better accuracy
                scoreThreshold: 0.6  // Higher confidence threshold
            })
        ).withFaceLandmarks().withFaceDescriptor();

        if (detections && detections.descriptor) {
            // Additional quality check: ensure detection confidence is high
            if (detections.detection.score < 0.7) {
                if (messageElement) messageElement.innerText = 'Face detected but quality too low. Please improve lighting and face the camera directly.';
                console.warn('Low detection confidence:', detections.detection.score);
                return null;
            }
            if (messageElement) messageElement.innerText = 'Face detected. Generating embedding...';
            return Array.from(detections.descriptor);
        } else {
            if (messageElement) messageElement.innerText = 'No face detected. Please ensure your face is clearly visible.';
            console.warn('No face detected.');
            return null;
        }
    } catch (error) {
        if (messageElement) messageElement.innerText = 'Error processing face: ' + error.message;
        console.error('Error in getFaceEmbedding:', error);
        return null;
    }
}


// Function to switch between front and rear cameras
function switchCamera() {
    stopCamera();
    cameraFacingMode = (cameraFacingMode === 'user' ? 'environment' : 'user');
    startCamera(cameraFacingMode);
}

// Function to get the server IP from local storage
function getServerIp() {
    return localStorage.getItem('server_ip') || 'localhost:8000';
}

function getAccessToken() {
    return localStorage.getItem('access_token');
}

async function loginUser() {
    const messageElement = document.getElementById('message');
    if (messageElement) messageElement.innerText = 'Attempting to log in...';

    const faceEmbedding = await getFaceEmbedding();

    if (!faceEmbedding) {
        return; // No face detected or models not loaded (message already set by getFaceEmbedding)
    }

    const serverIp = getServerIp();
    if (!serverIp) {
        if (messageElement) messageElement.innerText = 'Server IP not set. Please go back to the home page.';
        console.error('Server IP not set.');
        return;
    }

    try {
        const response = await fetch(`${serverIp}/api/auth/login-with-face`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ face_embedding: faceEmbedding }),
        });

        const data = await response.json();

        if (response.ok) {
            localStorage.setItem('access_token', data.access_token);
            const userType = data.user_type; 
            const username = data.username; // Get username from response
            if (messageElement) messageElement.innerText = `Welcome ${username}! Login successful.`;
            
            setTimeout(() => {
                if (userType === 'student') {
                    window.location.href = 'student_dashboard.html';
                } else if (userType === 'faculty') {
                    window.location.href = 'faculty_dashboard.html';
                } else {
                    console.error('Unknown user type received:', userType);
                    window.location.href = 'index.html';
                }
            }, 2000); // Increased delay to 2 seconds
            
        } else {
            if (messageElement) messageElement.innerText = `Login failed: ${data.detail || 'Unknown error'}`;
            console.error('Login failed:', data);
        }
    } catch (error) {
        if (messageElement) messageElement.innerText = 'Network error or server unreachable.';
        console.error('Fetch error:', error);
    }
}

async function verifyFace(endpoint, successRedirect, failureMessage) {
    const messageElement = document.getElementById('message');
    if (messageElement) messageElement.innerText = 'Verifying face...';
    
    const faceEmbedding = await getFaceEmbedding();

    if (!faceEmbedding) {
        return; // Message already set by getFaceEmbedding
    }

    const serverIp = getServerIp();
    const accessToken = getAccessToken();

    if (!serverIp || !accessToken) {
        if (messageElement) messageElement.innerText = 'Authentication error. Please log in again.';
        console.error('Authentication error: Server IP or Access Token missing.');
        return;
    }

    // Get session_id from sessionStorage if available
    const sessionId = sessionStorage.getItem('activeSessionId');
    const requestBody = { live_embedding: faceEmbedding };
    if (sessionId) {
        requestBody.session_id = sessionId;
    }

    try {
        const response = await fetch(`${serverIp}${endpoint}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${accessToken}`
            },
            body: JSON.stringify(requestBody),
        });

        const data = await response.json();

        if (response.ok) {
            if (messageElement) messageElement.innerText = 'Verification successful!';
            setTimeout(() => {
                window.location.href = successRedirect;
            }, 1000); // Short delay for user to see success message
        } else {
            if (messageElement) messageElement.innerText = `${failureMessage}: ${data.detail || 'Unknown error'}`;
            console.error('Verification failed:', data);
        }
    } catch (error) {
        if (messageElement) messageElement.innerText = 'Network error or server unreachable.';
        console.error('Fetch error:', error);
    }
}


// --- PWA Service Worker Registration ---
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        navigator.serviceWorker.register('/sw.js')
            .then(registration => {
                console.log('ServiceWorker registration successful with scope: ', registration.scope);
            })
            .catch(err => {
                console.log('ServiceWorker registration failed: ', err);
            });
    });
}

// --- Camera Handling ---
// On pages with a video element, camera will be initialized and can be switched.
// The initial camera will be set by the individual HTML pages.

// --- Face Scanning and API Calls ---
// The following are placeholders for the actual implementation.

// Login Page (login.html)
// 1. Capture a frame from the video stream.
// 2. Convert the frame to a format the backend can process (e.2.g., base64).
// 3. Send the image data to the backend's /api/auth/login-with-face endpoint.
// 4. On success, store the access token and user role in local storage.
// 5. Redirect to the appropriate dashboard (student or faculty).

// Login functionality
async function loginWithFace() {
    try {
        showMessage("Capturing face...");
        const imageData = captureFrame();
        
        const response = await fetch(getApiUrl('/api/auth/login-with-face'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ image_base64: imageData.split(',')[1] })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            localStorage.setItem('access_token', data.access_token);
            localStorage.setItem('user_role', data.user_role);
            
            if (data.user_role === 'student') {
                window.location.href = 'student_dashboard.html';
            } else if (data.user_role === 'faculty') {
                window.location.href = 'faculty_dashboard.html';
            }
        } else {
            showMessage(data.detail || "Login failed", "error");
        }
    } catch (error) {
        showMessage("Network error", "error");
    }
}

// Faculty verification
async function verifyFaculty() {
    try {
        showMessage("Scanning faculty...");
        const imageData = captureFrame();
        
        const response = await fetch(getApiUrl('/api/attendance/verify-faculty'), {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${getAccessToken()}`
            },
            body: JSON.stringify({ image_base64: imageData.split(',')[1] })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showMessage("Faculty verified! Proceed to student scan.", "success");
            setTimeout(() => {
                window.location.href = 'mark_attendance_student_scan.html';
            }, 2000);
        } else {
            showMessage(data.detail || "Faculty verification failed", "error");
        }
    } catch (error) {
        showMessage("Network error", "error");
    }
}

// Student verification
async function verifyStudent() {
    try {
        showMessage("Scanning student...");
        const imageData = captureFrame();
        
        const response = await fetch(getApiUrl('/api/attendance/verify-student'), {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${getAccessToken()}`
            },
            body: JSON.stringify({ image_base64: imageData.split(',')[1] })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showMessage("Attendance marked successfully!", "success");
            setTimeout(() => {
                window.location.href = 'student_dashboard.html';
            }, 2000);
        } else {
            showMessage(data.detail || "Student verification failed", "error");
        }
    } catch (error) {
        showMessage("Network error", "error");
    }
}

// Load student attendance
async function loadStudentAttendance() {
    try {
        const response = await fetch(getApiUrl('/api/attendance/student/me'), {
            headers: { 'Authorization': `Bearer ${getAccessToken()}` }
        });
        
        const data = await response.json();
        
        if (response.ok) {
            displayAttendanceTable(data);
        } else {
            showMessage("Failed to load attendance", "error");
        }
    } catch (error) {
        showMessage("Network error", "error");
    }
}

// Manual Attendance (manual_attendance.html)
// 1. When the form is submitted, get the selected student, class, date, and status.
// 2. Make a POST request to a (yet to be created) /api/attendance/manual endpoint with the data.
// 3. On success, display a success message.


// Helper functions for session-based attendance
function getServerUrl() {
    const serverIp = getServerIp();
    return serverIp.startsWith('http') ? serverIp : `http://${serverIp}`;
}

function getToken() {
    return getAccessToken();
}
