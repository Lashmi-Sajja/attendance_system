#!/usr/bin/env python3
"""
Student enrollment CLI — reads zip archives of student photos, extracts ArcFace
embeddings using InsightFace buffalo_l, and populates the students table.

Usage:
    python enroll_students.py \
        --zip "../Prototype/backend/data/2023 Students Photos for WINGS AI.zip" \
        --zip "../Prototype/backend/data/2024 Batch Photos for WINGS AI (2).zip" \
        --zip "../Prototype/backend/data/2025 Photos for WINGS AI (1).zip" \
        --zip "../Prototype/backend/data/2022 LE Photos.zip" \
        [--db-url postgresql://user:pass@host/db] \
        [--dry-run]

DATABASE_URL env var (or .env file) is used when --db-url is not provided.

student_name is left NULL — backfill with a CSV later when names are available.
"""

import argparse
import io
import os
import sys
import zipfile
from pathlib import Path

import cv2
import numpy as np
import psycopg2
from insightface.app import FaceAnalysis

# ---------------------------------------------------------------------------
# Try to load .env so DATABASE_URL is available without --db-url
# ---------------------------------------------------------------------------
try:
    from dotenv import load_dotenv
    _env_path = Path(__file__).parent.parent / "Prototype" / "backend" / ".env"
    if _env_path.exists():
        load_dotenv(_env_path)
except ImportError:
    pass  # python-dotenv not installed; rely on shell env or --db-url flag

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".jfif"}
VALID_BATCH_PREFIXES = {"22", "23", "24", "25"}

DEPT_MAP = {
    "05": "CSE",
    "04": "ECE",
    "02": "EEE",
    "12": "IT",
    "66": "AIML",
}

# ---------------------------------------------------------------------------
# InsightFace singleton (no lock needed — CLI is single-threaded)
# ---------------------------------------------------------------------------
_face_app: FaceAnalysis | None = None


def _get_face_app() -> FaceAnalysis:
    global _face_app
    if _face_app is None:
        print("Loading InsightFace buffalo_l model (first call)...")
        app = FaceAnalysis(name="buffalo_l", allowed_modules=["detection", "recognition"])
        app.prepare(ctx_id=-1, det_thresh=0.5, det_size=(640, 640))
        _face_app = app
        print("Model loaded.\n")
    return _face_app


def extract_embedding_from_bytes(image_bytes: bytes) -> list[float] | None:
    """
    Decode image bytes, detect the largest face, return its 512-dim embedding.
    Returns None (and prints a warning) if no face is detected or decode fails.
    """
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        return None

    app = _get_face_app()
    faces = app.get(img)
    if not faces:
        return None

    best = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
    return best.embedding.tolist()


# ---------------------------------------------------------------------------
# Roll-number parsing
# ---------------------------------------------------------------------------
def extract_class_info(roll_no: str) -> tuple[int, str, int, str] | None:
    """
    Parse batch_year, department, year, section from a roll number.

    Roll number format: YYWHxADDNN  (e.g. 23WH1A0501)
      [:2]  — batch year suffix (23 → 2023)
      [6]   — section letter (A, B, C…)
      [7:9] — dept code (05=CSE, 04=ECE, 02=EEE, 12=IT, 66=AIML)
    """
    if len(roll_no) < 10:
        return None
    if roll_no[:2] not in VALID_BATCH_PREFIXES:
        return None

    try:
        batch_year = 2000 + int(roll_no[:2])
    except ValueError:
        return None

    section = roll_no[6].upper()
    dept_code = roll_no[7:9]
    department = DEPT_MAP.get(dept_code)
    if department is None:
        return None

    current_year = 2026
    year = max(1, min(4, current_year - batch_year + 1))

    return batch_year, department, year, section


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------
def get_or_create_class(cur, batch_year: int, department: str, year: int, section: str) -> int:
    """
    Atomically get or create a class row. Returns class_id.
    Uses INSERT ... ON CONFLICT DO NOTHING then SELECT to avoid TOCTOU race.
    """
    cur.execute(
        """
        INSERT INTO classes (batch_year, department, year, section)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT ON CONSTRAINT unique_class DO NOTHING
        """,
        (batch_year, department, year, section),
    )
    cur.execute(
        """
        SELECT class_id FROM classes
        WHERE batch_year=%s AND department=%s AND year=%s AND section=%s
        """,
        (batch_year, department, year, section),
    )
    return cur.fetchone()[0]


def student_exists(cur, roll_no: str) -> bool:
    cur.execute("SELECT 1 FROM students WHERE roll_no=%s", (roll_no,))
    return cur.fetchone() is not None


def insert_student(cur, roll_no: str, class_id: int, embedding: list[float]) -> bool:
    """
    Insert student row. Returns True if inserted, False if already existed.
    student_name left NULL — backfill via CSV later.
    """
    cur.execute(
        """
        INSERT INTO students (roll_no, class_id, student_face_embedding)
        VALUES (%s, %s, %s)
        ON CONFLICT (roll_no) DO NOTHING
        """,
        (roll_no, class_id, embedding),
    )
    return cur.rowcount == 1


# ---------------------------------------------------------------------------
# Core enrollment logic
# ---------------------------------------------------------------------------
def process_zip(
    zip_path: str,
    conn,
    dry_run: bool,
    no_face_log: list[str],
) -> dict:
    """
    Process a single zip file. Returns counts dict.
    Skips the 2022 RAR-containing zip automatically.
    """
    counts = {"total": 0, "enrolled": 0, "skipped_exists": 0, "no_face": 0, "error": 0}
    zip_name = Path(zip_path).name

    # Skip the 2022.zip that contains RAR archives
    if zip_name == "2022.zip":
        print(f"[SKIP] {zip_name} — contains RAR archives, cannot process directly.")
        print("       Extract the RARs manually and re-run on the resulting folder or re-zipped images.\n")
        return counts

    print(f"{'='*60}")
    print(f"Processing: {zip_name}")
    print(f"{'='*60}")

    try:
        zf = zipfile.ZipFile(zip_path, "r")
    except zipfile.BadZipFile as e:
        print(f"[ERROR] Cannot open zip: {e}\n")
        counts["error"] += 1
        return counts

    with zf:
        entries = [
            name for name in zf.namelist()
            if Path(name).suffix.lower() in VALID_EXTENSIONS
        ]

        for entry in entries:
            stem = Path(entry).stem.upper().strip()
            roll_no = stem

            class_info = extract_class_info(roll_no)
            if class_info is None:
                # Not a roll-number filename — silently skip (folder names, misc files)
                continue

            counts["total"] += 1
            batch_year, department, year, section = class_info

            # Read image bytes in-memory — never touch disk
            try:
                image_bytes = zf.read(entry)
            except Exception as e:
                print(f"  [ERROR] {roll_no}: could not read from zip — {e}")
                counts["error"] += 1
                continue

            # Extract embedding
            embedding = extract_embedding_from_bytes(image_bytes)
            if embedding is None:
                print(f"  [NO FACE] {roll_no}")
                counts["no_face"] += 1
                no_face_log.append(f"{roll_no}\t{zip_name}\t{entry}")
                continue

            if dry_run:
                print(f"  [DRY-RUN] {roll_no} — {department} year {year} section {section} — embedding OK")
                counts["enrolled"] += 1
                continue

            # Write to DB
            cur = conn.cursor()
            try:
                if student_exists(cur, roll_no):
                    print(f"  [EXISTS] {roll_no}")
                    counts["skipped_exists"] += 1
                    conn.rollback()
                    continue

                class_id = get_or_create_class(cur, batch_year, department, year, section)
                inserted = insert_student(cur, roll_no, class_id, embedding)
                conn.commit()

                if inserted:
                    print(f"  [OK] {roll_no} — {department} year {year} section {section}")
                    counts["enrolled"] += 1
                else:
                    # ON CONFLICT caught a race — row already existed
                    print(f"  [EXISTS] {roll_no}")
                    counts["skipped_exists"] += 1

            except Exception as e:
                print(f"  [ERROR] {roll_no}: {e}")
                conn.rollback()
                counts["error"] += 1

    print()
    return counts


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="Enroll students from zip archives into the attendance DB."
    )
    parser.add_argument(
        "--zip",
        dest="zips",
        action="append",
        required=True,
        metavar="PATH",
        help="Path to a student photos zip file. Repeat for multiple zips.",
    )
    parser.add_argument(
        "--db-url",
        default=None,
        help="PostgreSQL connection URL. Falls back to DATABASE_URL env var.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Process images and count faces but do not write to the database.",
    )
    args = parser.parse_args()

    db_url = args.db_url or os.environ.get("DATABASE_URL")
    if not db_url and not args.dry_run:
        print("ERROR: No database URL provided. Use --db-url or set DATABASE_URL.")
        sys.exit(1)

    if args.dry_run:
        print("*** DRY-RUN MODE — no database writes ***\n")

    # Connect and register pgvector adapter
    conn = None
    if not args.dry_run:
        try:
            conn = psycopg2.connect(db_url)
            conn.autocommit = False
            from pgvector.psycopg2 import register_vector
            register_vector(conn)
        except Exception as e:
            print(f"ERROR: Could not connect to database — {e}")
            sys.exit(1)

    totals = {"total": 0, "enrolled": 0, "skipped_exists": 0, "no_face": 0, "error": 0}
    no_face_log: list[str] = []

    for zip_path in args.zips:
        counts = process_zip(zip_path, conn, args.dry_run, no_face_log)
        for key in totals:
            totals[key] += counts[key]

    if conn:
        conn.close()

    # Write no_face report
    if no_face_log:
        report_path = Path(__file__).parent / "no_face.txt"
        with open(report_path, "w") as f:
            f.write("roll_no\tzip_file\tzip_entry\n")
            f.write("\n".join(no_face_log))
            f.write("\n")
        print(f"No-face report written to: {report_path}")

    # Final summary
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"  Total photos found:   {totals['total']}")
    if args.dry_run:
        print(f"  Face detected:        {totals['enrolled']}")
    else:
        print(f"  Enrolled (new):       {totals['enrolled']}")
        print(f"  Skipped (existed):    {totals['skipped_exists']}")
    print(f"  No face detected:     {totals['no_face']}")
    print(f"  Errors:               {totals['error']}")
    print("=" * 60)

    if args.dry_run:
        print("\nRe-run without --dry-run to write to the database.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user.")
        sys.exit(1)
