# app/main.py
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from app.api.endpoints import auth, admin, attendance, session, timetable
from app.schemas.user import User as UserSchema
from app.core.security import get_current_user
from app.config import FRONTEND_URL

app = FastAPI()

# --- CORS Configuration ---
# Create a set for allowed origins to handle trailing slashes robustly.
origins = {
    "http://localhost",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
    "https://attendance-system-wingsai-prototype.netlify.app", # Add deployed frontend
}

if FRONTEND_URL:
    # Add the frontend URL from environment variables, both with and without a trailing slash
    origins.add(FRONTEND_URL)
    origins.add(FRONTEND_URL.rstrip('/'))

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Temporarily allow all origins for testing CORS
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# --- End of CORS Configuration ---

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])
app.include_router(attendance.router, prefix="/api/attendance", tags=["attendance"])
app.include_router(session.router, prefix="/api/session", tags=["session"])
app.include_router(timetable.router, prefix="/api/timetable", tags=["timetable"])

@app.get("/")
def read_root():
    return {"message": "Attendance System Backend"}

@app.get("/users/me", response_model=UserSchema)
async def read_users_me(current_user: UserSchema = Depends(get_current_user)):
    return current_user
