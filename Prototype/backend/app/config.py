# app/config.py
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
JWT_SECRET = os.getenv("JWT_SECRET")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:8080")
# Set COOKIE_SECURE=true in production (Render uses HTTPS).
# False for local HTTP dev — SameSite=Lax works across localhost ports.
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
