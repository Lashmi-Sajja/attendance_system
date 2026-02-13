import os
import uuid
from datetime import datetime
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Load environment variables
load_dotenv()

# Ensure DATABASE_URL is set
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL environment variable not set. Please set it or add it to your .env file.")

# Import models
from app.models.attendance import Base, Class, Timetable, DayOfWeek
from app.models.user import User as DBUser # To ensure User model is loaded for relationships

# Setup database connection
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def create_dummy_data():
    db = SessionLocal()
    try:
        # Faculty ID is now optional. For dummy data, we can set it to None.
        faculty_id = None # No longer mandatory

        # 1. Check if a dummy Class entry already exists, otherwise create one
        dummy_class = db.query(Class).filter(Class.class_code == "DC101").first()
        if dummy_class:
            print(f"Using existing Dummy Class: ID={dummy_class.id}, Name='{dummy_class.class_name}'")
        else:
            dummy_class_id = uuid.uuid4()
            dummy_class = Class(
                id=dummy_class_id,
                class_name="Dummy Class 101",
                class_code="DC101",
            )
            db.add(dummy_class)
            db.flush() # Flush to get ID assigned if needed, but we assign manually
            print(f"Created new Dummy Class: ID={dummy_class.id}, Name='{dummy_class.class_name}'")

        # 2. Create a dummy Timetable entry
        dummy_timetable_id = uuid.uuid4()
        
        # Example: Monday, 9 AM
        # You can change DayOfWeek and period as needed for your tests
        dummy_timetable = Timetable(
            id=dummy_timetable_id,
            class_id=dummy_class.id,
            day_of_week=DayOfWeek.monday, # Change this day for testing
            period=9, # Change this hour for testing (e.g., 9, 10, 11, 13, 14, 15)
            faculty_id=faculty_id
        )
        db.add(dummy_timetable)

        db.commit()
        # Removed redundant class creation print as it's now handled by the if/else
        print(f"Dummy Timetable created: ID={dummy_timetable.id}, Day='{dummy_timetable.day_of_week.value}', Period={dummy_timetable.period}")
        print(f"Linked to Faculty ID: {dummy_timetable.faculty_id}")
        print("\nDummy data successfully added to the database.")

    except Exception as e:
        db.rollback()
        print(f"An error occurred: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    create_dummy_data()
