# app/main.py
import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.core.logging_config import setup_logging
from app.config import FRONTEND_URL, DATABASE_URL, JWT_SECRET
from app.api.endpoints import auth_v2, session_v2, attendance_v2, admin_v2

# ── Logging must be configured before anything else emits a record ─────────────
setup_logging()
logger = logging.getLogger(__name__)

# ── Startup validation — crash immediately on missing critical config ──────────
_missing = [name for name, val in [("DATABASE_URL", DATABASE_URL), ("JWT_SECRET", JWT_SECRET)] if not val]
if _missing:
    raise RuntimeError(
        f"Missing required environment variable(s): {', '.join(_missing)}. "
        "Set them in .env (local) or the Render dashboard (production) before starting."
    )

# ── App ────────────────────────────────────────────────────────────────────────
app = FastAPI(title="Attendance System API", version="2.0")

# ── CORS ───────────────────────────────────────────────────────────────────────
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

# ── Request logging middleware ─────────────────────────────────────────────────
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 1)
    logger.info(
        "request",
        extra={
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "duration_ms": duration_ms,
            "client_ip": request.client.host if request.client else None,
        },
    )
    return response

# ── Routers ────────────────────────────────────────────────────────────────────
app.include_router(auth_v2.router,        prefix="/api/v2/auth",       tags=["auth-v2"])
app.include_router(session_v2.router,     prefix="/api/v2/sessions",   tags=["sessions-v2"])
app.include_router(attendance_v2.router,  prefix="/api/v2/attendance", tags=["attendance-v2"])
app.include_router(admin_v2.router,       prefix="/api/v2/admin",      tags=["admin-v2"])

@app.get("/")
def read_root():
    return {
        "message": "Attendance System Backend",
        "version": "2.0",
        "endpoints": {
            "v2": "/api/v2/auth, /api/v2/sessions, /api/v2/attendance"
        }
    }
