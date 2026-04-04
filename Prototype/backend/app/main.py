# app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.endpoints import auth_v2, session_v2, attendance_v2, admin_v2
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
    allow_origins=list(origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# --- End of CORS Configuration ---

app.include_router(auth_v2.router, prefix="/api/v2/auth", tags=["auth-v2"])
app.include_router(session_v2.router, prefix="/api/v2/sessions", tags=["sessions-v2"])
app.include_router(attendance_v2.router, prefix="/api/v2/attendance", tags=["attendance-v2"])
app.include_router(admin_v2.router, prefix="/api/v2/admin", tags=["admin-v2"])

@app.get("/")
def read_root():
    return {
        "message": "Attendance System Backend",
        "version": "2.0",
        "endpoints": {
            "v2": "/api/v2/auth, /api/v2/sessions, /api/v2/attendance"
        }
    }
