# app/database.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool
from app.config import DATABASE_URL

# Connection pooling for 2000 students + 400 faculty
# pool_size: base connections (always open)
# max_overflow: additional connections when needed
# pool_timeout: wait time for connection (seconds)
# pool_recycle: recycle connections after N seconds (prevents stale connections)
# pool_pre_ping: verify connection before using
engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=20,              # 20 base connections
    max_overflow=40,           # +40 overflow = 60 total max
    pool_timeout=30,           # Wait 30s for connection
    pool_recycle=3600,         # Recycle after 1 hour
    pool_pre_ping=True,        # Test connection before use
    echo=False                 # Set True for SQL debugging
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
