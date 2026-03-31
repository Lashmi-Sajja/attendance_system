// API V2 Client - Minimal implementation for new schema
const API_V2_BASE = API_BASE_URL + '/api/v2';

// ============================================================================
// AUTHENTICATION
// ============================================================================

async function loginWithFaceV2(imageBlob) {
    // No Content-Type header — browser sets the multipart boundary automatically
    const form = new FormData();
    form.append('image', imageBlob, 'frame.jpg');

    const response = await fetch(`${API_V2_BASE}/auth/login`, {
        method: 'POST',
        body: form
    });

    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Login failed');
    }

    return await response.json();
}

// ============================================================================
// SESSIONS
// ============================================================================

async function getActiveSessionsV2() {
    const token = localStorage.getItem('access_token');
    const response = await fetch(`${API_V2_BASE}/sessions/active`, {
        headers: { 'Authorization': `Bearer ${token}` }
    });

    if (!response.ok) throw new Error('Failed to fetch sessions');
    return await response.json();
}

async function startSessionV2(assignId) {
    const token = localStorage.getItem('access_token');
    const response = await fetch(`${API_V2_BASE}/sessions/start`, {
        method: 'POST',
        headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ assign_id: assignId })
    });

    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to start session');
    }

    return await response.json();
}

async function endSessionV2(sessionId) {
    const token = localStorage.getItem('access_token');
    const response = await fetch(`${API_V2_BASE}/sessions/end/${sessionId}`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` }
    });

    if (!response.ok) throw new Error('Failed to end session');
    return await response.json();
}

async function getFacultyAssignmentsV2() {
    const token = localStorage.getItem('access_token');
    const response = await fetch(`${API_V2_BASE}/sessions/faculty/assignments`, {
        headers: { 'Authorization': `Bearer ${token}` }
    });

    if (!response.ok) throw new Error('Failed to fetch assignments');
    return await response.json();
}

// ============================================================================
// ATTENDANCE
// ============================================================================

async function markAttendanceV2(sessionId, imageBlob) {
    const token = localStorage.getItem('access_token');
    // No Content-Type header — browser sets the multipart boundary automatically
    const form = new FormData();
    form.append('session_id', sessionId);
    form.append('image', imageBlob, 'frame.jpg');

    const response = await fetch(`${API_V2_BASE}/attendance/mark`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` },
        body: form
    });

    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to mark attendance');
    }

    return await response.json();
}

async function getSessionAttendanceV2(sessionId) {
    const token = localStorage.getItem('access_token');
    const response = await fetch(`${API_V2_BASE}/attendance/session/${sessionId}`, {
        headers: { 'Authorization': `Bearer ${token}` }
    });

    if (!response.ok) throw new Error('Failed to fetch attendance');
    return await response.json();
}

async function getStudentAttendanceV2(startDate = null, endDate = null) {
    const token = localStorage.getItem('access_token');
    let url = `${API_V2_BASE}/attendance/student`;

    if (startDate && endDate) {
        url += `?start_date=${startDate}&end_date=${endDate}`;
    }

    const response = await fetch(url, {
        headers: { 'Authorization': `Bearer ${token}` }
    });

    if (!response.ok) throw new Error('Failed to fetch attendance');
    return await response.json();
}
