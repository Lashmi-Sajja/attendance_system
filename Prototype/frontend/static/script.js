// This file would contain the JavaScript for interacting with the camera and backend API.
console.log("script.js loaded.");

// ===================================================================================
// CONFIGURATION
// ===================================================================================
// Set the base URL for your deployed backend here.
const API_BASE_URL = 'https://attendance-system-rs9e.onrender.com'; // For local testing
const MODEL_URL = './static/models';
const AUTO_LOGOUT_TIME = 30 * 60 * 1000; // 30 minutes — matches server JWT expiry
const LOGOUT_WARNING_TIME = 25 * 60 * 1000; // 25 minutes - show warning

// ===================================================================================
// AUTO-LOGOUT FUNCTIONALITY
// ===================================================================================
let logoutTimer = null;
let warningTimer = null;

function startAutoLogoutTimer() {
    // Clear any existing timers
    clearAutoLogoutTimers();
    
    // Set warning timer (30 minutes)
    warningTimer = setTimeout(() => {
        alert('Your session will expire in 5 minutes. Please save your work.');
    }, LOGOUT_WARNING_TIME);
    
    // Set logout timer (35 minutes)
    logoutTimer = setTimeout(() => {
        performAutoLogout();
    }, AUTO_LOGOUT_TIME);
    
    console.log('Auto-logout timer started: will logout in 35 minutes');
}

function clearAutoLogoutTimers() {
    if (logoutTimer) {
        clearTimeout(logoutTimer);
        logoutTimer = null;
    }
    if (warningTimer) {
        clearTimeout(warningTimer);
        warningTimer = null;
    }
}

function performAutoLogout() {
    console.log('Auto-logout triggered');
    localStorage.removeItem('access_token');
    localStorage.removeItem('user_type');
    localStorage.removeItem('server_ip');
    alert('Your session has expired for security reasons. Please login again.');
    window.location.href = 'login_v2.html';
}

// Reset timer on user activity (optional - keeps session alive with activity)
function resetAutoLogoutTimer() {
    if (localStorage.getItem('access_token')) {
        startAutoLogoutTimer();
    }
}

// Start timer when page loads if user is logged in
window.addEventListener('DOMContentLoaded', () => {
    if (localStorage.getItem('access_token')) {
        startAutoLogoutTimer();
    }
});

// ===================================================================================
// FACE-API.JS MODEL LOADING
// ===================================================================================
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

// ===================================================================================
// CAMERA MANAGEMENT
// ===================================================================================
let currentStream; // To store the current camera stream
let cameraFacingMode = 'user'; // 'user' for front camera, 'environment' for rear camera
let currentZoom = 1; // Current zoom level
let zoomCapabilities = null; // Store zoom capabilities of current camera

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
            const label = device.label.toLowerCase();
            if (facingMode === 'user' && (label.includes('front') || label.includes('face'))) {
                idealDeviceId = device.deviceId;
                break;
            } else if (facingMode === 'environment' && (label.includes('back') || label.includes('environment'))) {
                idealDeviceId = device.deviceId;
                break;
            }
        }
        
        if (!idealDeviceId && videoDevices.length > 0) {
            idealDeviceId = videoDevices[0].deviceId; 
            console.warn(`Ideal camera for facing mode '${facingMode}' not found, falling back to:`, videoDevices[0].label);
        } else if (!idealDeviceId && videoDevices.length === 0) {
            console.error("No video input devices found.");
            return;
        }


        const constraints = {
            video: {
                deviceId: idealDeviceId ? { exact: idealDeviceId } : undefined,
                facingMode: facingMode
            }
        };

        const stream = await navigator.mediaDevices.getUserMedia(constraints);
        currentStream = stream;
        video.srcObject = stream;
        
        // Check zoom capabilities
        const videoTrack = stream.getVideoTracks()[0];
        const capabilities = videoTrack.getCapabilities();
        if (capabilities.zoom) {
            zoomCapabilities = {
                min: capabilities.zoom.min,
                max: capabilities.zoom.max,
                step: capabilities.zoom.step || 0.1
            };
            console.log('Zoom supported:', zoomCapabilities);
            updateZoomUI();
        } else {
            zoomCapabilities = null;
            console.log('Zoom not supported on this device');
        }
        
        console.log(`Camera started with facing mode: ${facingMode}`);
    } catch (err) {
        console.error("Error accessing the camera: ", err);
        alert("Error accessing the camera. Please ensure camera permissions are granted.");
    }
}

// Function to switch between front and rear cameras
function switchCamera() {
    stopCamera();
    cameraFacingMode = (cameraFacingMode === 'user' ? 'environment' : 'user');
    currentZoom = 1; // Reset zoom when switching cameras
    startCamera(cameraFacingMode);
}

// ===================================================================================
// ZOOM CONTROLS
// ===================================================================================
function updateZoomUI() {
    const slider = document.getElementById('zoom-slider');
    const zoomInBtn = document.getElementById('zoom-in-button');
    const zoomOutBtn = document.getElementById('zoom-out-button');
    
    if (!slider) return;
    
    if (zoomCapabilities) {
        slider.min = zoomCapabilities.min;
        slider.max = zoomCapabilities.max;
        slider.step = zoomCapabilities.step;
        slider.value = currentZoom;
        slider.disabled = false;
        if (zoomInBtn) zoomInBtn.disabled = false;
        if (zoomOutBtn) zoomOutBtn.disabled = false;
    } else {
        slider.disabled = true;
        if (zoomInBtn) zoomInBtn.disabled = true;
        if (zoomOutBtn) zoomOutBtn.disabled = true;
    }
}

async function applyZoom(zoomLevel) {
    if (!currentStream || !zoomCapabilities) return;
    
    const videoTrack = currentStream.getVideoTracks()[0];
    const constraints = { advanced: [{ zoom: zoomLevel }] };
    
    try {
        await videoTrack.applyConstraints(constraints);
        currentZoom = zoomLevel;
        console.log('Zoom applied:', zoomLevel);
    } catch (err) {
        console.error('Error applying zoom:', err);
    }
}

function initZoomControls() {
    const slider = document.getElementById('zoom-slider');
    const zoomInBtn = document.getElementById('zoom-in-button');
    const zoomOutBtn = document.getElementById('zoom-out-button');
    
    if (slider) {
        slider.addEventListener('input', (e) => {
            applyZoom(parseFloat(e.target.value));
        });
    }
    
    if (zoomInBtn) {
        zoomInBtn.addEventListener('click', () => {
            if (!zoomCapabilities) return;
            const newZoom = Math.min(currentZoom + 0.5, zoomCapabilities.max);
            slider.value = newZoom;
            applyZoom(newZoom);
        });
    }
    
    if (zoomOutBtn) {
        zoomOutBtn.addEventListener('click', () => {
            if (!zoomCapabilities) return;
            const newZoom = Math.max(currentZoom - 0.5, zoomCapabilities.min);
            slider.value = newZoom;
            applyZoom(newZoom);
        });
    }
}

// ===================================================================================
// FACIAL RECOGNITION & EMBEDDING
// ===================================================================================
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

    if (!displaySize || displaySize.width === 0 || displaySize.height === 0) {
        displaySize = { width: video.videoWidth, height: video.videoHeight };
    }

    try {
        const detections = await faceapi.detectSingleFace(
            video,
            new faceapi.TinyFaceDetectorOptions({ 
                inputSize: 416,
                scoreThreshold: 0.6
            })
        ).withFaceLandmarks().withFaceDescriptor();

        if (detections && detections.descriptor) {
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

// ===================================================================================
// API INTERACTION
// ===================================================================================

function getAccessToken() {
    return localStorage.getItem('access_token');
}

// Helper functions for dashboard pages
function getToken() {
    return localStorage.getItem('access_token');
}

function getServerUrl() {
    // Try to get from localStorage first (set by user on login page)
    const storedUrl = localStorage.getItem('server_ip');
    if (storedUrl) {
        return storedUrl.startsWith('http') ? storedUrl : `http://${storedUrl}`;
    }
    // Fall back to API_BASE_URL
    return API_BASE_URL;
}

async function loginUser() {
    const messageElement = document.getElementById('message');
    if (messageElement) messageElement.innerText = 'Attempting to log in...';

    const faceEmbedding = await getFaceEmbedding();

    if (!faceEmbedding) {
        return; // Message handled by getFaceEmbedding
    }

    try {
        const response = await fetch(`${API_BASE_URL}/api/auth/login-with-face`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ face_embedding: faceEmbedding }),
        });

        const data = await response.json();

        if (response.ok) {
            localStorage.setItem('access_token', data.access_token);
            localStorage.setItem('user_type', data.user_type); // Store user role
            localStorage.setItem('server_ip', API_BASE_URL); // Ensure server_ip is set
            
            // Start auto-logout timer after successful login
            startAutoLogoutTimer();
            
            const userType = data.user_type; 
            const username = data.username;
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
            }, 2000);
            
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
        return; // Message handled by getFaceEmbedding
    }

    const accessToken = getAccessToken();

    if (!accessToken) {
        if (messageElement) messageElement.innerText = 'Authentication error. Please log in again.';
        console.error('Authentication error: Access Token missing.');
        return;
    }

    const sessionId = sessionStorage.getItem('activeSessionId');
    const requestBody = { live_embedding: faceEmbedding };
    if (sessionId) {
        requestBody.session_id = sessionId;
    }

    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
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
            }, 1000);
        } else {
            if (messageElement) messageElement.innerText = `${failureMessage}: ${data.detail || 'Unknown error'}`;
            console.error('Verification failed:', data);
        }
    } catch (error) {
        if (messageElement) messageElement.innerText = 'Network error or server unreachable.';
        console.error('Fetch error:', error);
    }
}

// ===================================================================================
// PWA SERVICE WORKER
// ===================================================================================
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
