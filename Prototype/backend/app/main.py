# app/main.py
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware # Import CORSMiddleware
from app.api.endpoints import auth, admin, attendance, session # Added session import
from app.schemas.user import User as UserSchema # Import UserSchema for response model
from app.core.security import get_current_user # You will create this
from app.config import FRONTEND_URL # Import FRONTEND_URL

app = FastAPI()

# Add CORS middleware
origins = [
    "http://localhost",
    "http://localhost:8080", # Allow your frontend origin
    "http://127.0.0.1:8080", # Allow your frontend origin
    FRONTEND_URL # Dynamically add frontend URL
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"]) # Added admin router
app.include_router(attendance.router, prefix="/api/attendance", tags=["attendance"]) # Added attendance router
app.include_router(session.router, prefix="/api/attendance", tags=["session"]) # Added session router

@app.get("/")
def read_root():
    return {"message": "Attendance System Backend"}

@app.get("/users/me", response_model=UserSchema)
async def read_users_me(current_user: UserSchema = Depends(get_current_user)):
    return current_user
