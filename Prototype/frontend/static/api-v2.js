// API V2 Client
// All requests send credentials: 'include' so the HttpOnly auth cookie is
// attached automatically. No token is ever read from or written to localStorage.
const API_V2_BASE = API_BASE_URL + '/api/v2';

// ============================================================================
// AUTHENTICATION
// ============================================================================

async function loginWithFaceV2(imageBlob) {
    const form = new FormData();
    form.append('image', imageBlob, 'frame.jpg');

    const response = await fetch(`${API_V2_BASE}/auth/login`, {
        method: 'POST',
        credentials: 'include',
        body: form
    });

    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Login failed');
    }

    return await response.json();
}

async function logoutV2() {
    try {
        await fetch(`${API_V2_BASE}/auth/logout`, {
            method: 'POST',
            credentials: 'include',
        });
    } catch (_) {
        // Best-effort — clear local state regardless
    }
    localStorage.removeItem('user_id');
    localStorage.removeItem('user_type');
    localStorage.removeItem('user_info');
}

// ============================================================================
// SESSIONS
// ============================================================================

async function getActiveSessionsV2() {
    const response = await fetch(`${API_V2_BASE}/sessions/active`, {
        credentials: 'include',
    });

    if (!response.ok) throw new Error('Failed to fetch sessions');
    return await response.json();
}

async function startSessionV2(assignId) {
    const response = await fetch(`${API_V2_BASE}/sessions/start`, {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ assign_id: assignId })
    });

    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to start session');
    }

    return await response.json();
}

async function endSessionV2(sessionId) {
    const response = await fetch(`${API_V2_BASE}/sessions/end/${sessionId}`, {
        method: 'POST',
        credentials: 'include',
    });

    if (!response.ok) throw new Error('Failed to end session');
    return await response.json();
}

async function getFacultyAssignmentsV2() {
    const response = await fetch(`${API_V2_BASE}/sessions/faculty/assignments`, {
        credentials: 'include',
    });

    if (!response.ok) throw new Error('Failed to fetch assignments');
    return await response.json();
}

// ============================================================================
// ATTENDANCE
// ============================================================================

async function markAttendanceV2(sessionId, imageBlob) {
    const form = new FormData();
    form.append('session_id', sessionId);
    form.append('image', imageBlob, 'frame.jpg');

    const response = await fetch(`${API_V2_BASE}/attendance/mark`, {
        method: 'POST',
        credentials: 'include',
        body: form
    });

    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to mark attendance');
    }

    return await response.json();
}

async function getSessionAttendanceV2(sessionId) {
    const response = await fetch(`${API_V2_BASE}/attendance/session/${sessionId}`, {
        credentials: 'include',
    });

    if (!response.ok) throw new Error('Failed to fetch attendance');
    return await response.json();
}

async function getStudentAttendanceV2(startDate = null, endDate = null) {
    let url = `${API_V2_BASE}/attendance/student`;

    if (startDate && endDate) {
        url += `?start_date=${startDate}&end_date=${endDate}`;
    }

    const response = await fetch(url, {
        credentials: 'include',
    });

    if (!response.ok) throw new Error('Failed to fetch attendance');
    return await response.json();
}
