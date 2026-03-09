import argparse
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.base import Base
from app.models.timetable import ClassRoom, DayOfWeek, TimetableEntry
from app.models.user import User


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Seed timetable test data")
    parser.add_argument("--file", default="data/timetable_test_data.json", help="Path to test data JSON")
    parser.add_argument("--dry-run", action="store_true", help="Validate input without writing")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    load_dotenv()

    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is not set")

    payload_path = Path(args.file)
    if not payload_path.exists():
        raise FileNotFoundError(f"Test data file not found: {payload_path}")

    with payload_path.open("r", encoding="utf-8") as fp:
        payload = json.load(fp)

    engine = create_engine(database_url)
    Base.metadata.create_all(bind=engine)

    with Session(engine) as db:
        class_room_map = {}
        for class_row in payload.get("class_rooms", []):
            class_code = class_row["class_code"]
            existing = db.query(ClassRoom).filter(ClassRoom.class_code == class_code).first()
            if existing:
                class_room_map[class_code] = existing
                continue

            new_class = ClassRoom(
                class_name=class_row["class_name"],
                class_code=class_code,
            )
            db.add(new_class)
            db.flush()
            class_room_map[class_code] = new_class

        for entry in payload.get("entries", []):
            class_room = class_room_map.get(entry["class_code"])
            if not class_room:
                raise ValueError(f"Unknown class_code in entries: {entry['class_code']}")

            faculty = db.query(User).filter(User.full_name == entry["faculty_name"], User.role == "faculty").first()
            if not faculty:
                raise ValueError(f"Faculty user not found: {entry['faculty_name']}")

            day = DayOfWeek(entry["day_of_week"].lower())
            period_hour = int(entry["period_hour"])

            existing_entry = db.query(TimetableEntry).filter(
                TimetableEntry.class_room_id == class_room.id,
                TimetableEntry.day_of_week == day,
                TimetableEntry.period_hour == period_hour,
            ).first()
            if existing_entry:
                continue

            db.add(
                TimetableEntry(
                    class_room_id=class_room.id,
                    faculty_id=faculty.id,
                    day_of_week=day,
                    period_hour=period_hour,
                )
            )

        if args.dry_run:
            db.rollback()
            print("Dry run OK: timetable payload validated.")
            return

        db.commit()
        print("Timetable test data seeded successfully.")


if __name__ == "__main__":
    main()
