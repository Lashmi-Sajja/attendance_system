# app/main.py
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from app.api.endpoints import auth, admin, attendance, session
from app.api.endpoints import auth_v2, session_v2, attendance_v2
from app.schemas.user import User as UserSchema
from app.core.security import get_current_user
from app.config import FRONTEND_URL

app = FastAPI(title="Attendance System API", version="2.0")

# --- CORS Configuration ---
origins = {
    "http://localhost",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
    "https://attendance-system-wingsai-prototype.netlify.app",
}

if FRONTEND_URL:
    origins.add(FRONTEND_URL)
    origins.add(FRONTEND_URL.rstrip('/'))

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# --- End of CORS Configuration ---

# Old endpoints (users table schema)
app.include_router(auth.router, prefix="/api/auth", tags=["auth-v1"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])
app.include_router(attendance.router, prefix="/api/attendance", tags=["attendance-v1"])
app.include_router(session.router, prefix="/api/session", tags=["session-v1"])

# New endpoints (students/faculty schema)
app.include_router(auth_v2.router, prefix="/api/v2/auth", tags=["auth-v2"])
app.include_router(session_v2.router, prefix="/api/v2/sessions", tags=["sessions-v2"])
app.include_router(attendance_v2.router, prefix="/api/v2/attendance", tags=["attendance-v2"])

@app.get("/")
def read_root():
    return {
        "message": "Attendance System Backend",
        "version": "2.0",
        "endpoints": {
            "v1": "/api/auth, /api/session, /api/attendance (old schema)",
            "v2": "/api/v2/auth, /api/v2/sessions, /api/v2/attendance (new schema)"
        }
    }

@app.get("/users/me", response_model=UserSchema)
async def read_users_me(current_user: UserSchema = Depends(get_current_user)):
    return current_user
