# /cron/end_overdue_sessions.py
import os
import sys
from datetime import datetime
import logging

# Add the project root to the Python path to allow importing from 'app'
# This is necessary because this script will be run as a standalone process.
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

from app.models.session import AttendanceSession

# --- Configuration & Logging ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Load environment variables from .env file
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    logging.error("DATABASE_URL environment variable not set. Exiting.")
    sys.exit(1)

# --- Database Setup ---
try:
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    logging.info("Database engine created successfully.")
except Exception as e:
    logging.error(f"Failed to create database engine: {e}")
    sys.exit(1)

def end_overdue_sessions():
    """
    Finds and ends all active sessions where the current time has surpassed
    the session's `expected_end_time`.
    """
    logging.info("Starting task: End Overdue Sessions")
    db = SessionLocal()
    
    try:
        # Get the current time, aware of the local timezone of the server
        now = datetime.now().astimezone()
        
        overdue_sessions = db.query(AttendanceSession).filter(
            AttendanceSession.is_active == True,
            AttendanceSession.expected_end_time < now
        ).all()
        
        if not overdue_sessions:
            logging.info("No overdue sessions found.")
            return

        logging.info(f"Found {len(overdue_sessions)} overdue session(s).")
        
        for session in overdue_sessions:
            logging.info(f"Ending session {session.id} (Class: {session.class_name}, Period: {session.period_hour})")
            session.is_active = False
            session.ended_at = now # Mark it as ended at the time the job runs
        
        db.commit()
        logging.info("Successfully ended all overdue sessions.")

    except Exception as e:
        logging.error(f"An error occurred while ending sessions: {e}")
        db.rollback()
    finally:
        db.close()
        logging.info("Database session closed.")

if __name__ == "__main__":
    end_overdue_sessions()
