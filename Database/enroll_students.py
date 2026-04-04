#!/usr/bin/env python3
"""
Student enrollment CLI — walks the extracted/ photo folders, extracts ArcFace
embeddings using InsightFace buffalo_l, and populates the students table.

Usage:
    python enroll_students.py \
        --dir "../Prototype/backend/data/extracted" \
        [--db-url postgresql://user:pass@host/db] \
        [--dry-run]

DATABASE_URL env var (or .env file) is used when --db-url is not provided.

Notes:
  - section is set to 'TBD' for all students — backfill when section data is available.
  - student_name is left NULL — backfill with a CSV later.
  - 2022 filenames are messy (e.g. 22WH1A0502_PHOTO.jpg) — roll number is
    extracted from the first 10 characters of the stem.
  - Safe to re-run: ON CONFLICT DO NOTHING skips already-enrolled students.
"""

import argparse
import os
import sys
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

# Placeholder section used for all students until real section data is provided
SECTION_PLACEHOLDER = "TBD"

# ---------------------------------------------------------------------------
# InsightFace singleton (CLI is single-threaded — no lock needed)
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


def extract_embedding_from_path(image_path: Path) -> list[float] | None:
    """
    Read image from disk, detect the largest face, return its 512-dim embedding.
    Returns None if the image can't be decoded or no face is detected.
    """
    img = cv2.imread(str(image_path))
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
def parse_roll_no(file_stem: str) -> str:
    """
    Extract the roll number from a filename stem.

    Clean files  : '23WH1A0501'       → '23WH1A0501'
    Messy 2022   : '22WH1A0502_PHOTO' → '22WH1A0502'
                   '22wh1a0503-photo_' → '22WH1A0503'
                   '22WH1A0505 - photo' → '22WH1A0505'

    Always take the first 10 characters (uppercased) — the roll number is
    always exactly 10 characters and always at the start of the filename.
    """
    return file_stem.strip()[:10].upper()


def extract_class_info(roll_no: str) -> tuple[int, str, int] | None:
    """
    Parse (batch_year, department, year) from a roll number.

    Roll number format: YYWHxSDDNN  (e.g. 23WH1A0501)
      [:2]  — batch year suffix  (23 → 2023)
      [6:8] — dept code          (05=CSE, 04=ECE, 02=EEE, 12=IT, 66=AIML)

    Section is NOT parsed here — it will be set to SECTION_PLACEHOLDER ('TBD')
    and backfilled later when the user provides section data.

    Returns None for filenames that are not valid roll numbers.
    """
    if len(roll_no) < 10:
        return None
    if roll_no[:2] not in VALID_BATCH_PREFIXES:
        return None

    try:
        batch_year = 2000 + int(roll_no[:2])
    except ValueError:
        return None

    dept_code = roll_no[6:8]
    department = DEPT_MAP.get(dept_code)
    if department is None:
        return None

    current_year = 2026
    year = max(1, min(4, current_year - batch_year + 1))

    return batch_year, department, year


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------
def get_or_create_class(cur, batch_year: int, department: str, year: int) -> int:
    """
    Atomically get or create a class row with section='TBD'.
    INSERT ... ON CONFLICT DO NOTHING then SELECT avoids TOCTOU race.
    """
    cur.execute(
        """
        INSERT INTO classes (batch_year, department, year, section)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT ON CONSTRAINT unique_class DO NOTHING
        """,
        (batch_year, department, year, SECTION_PLACEHOLDER),
    )
    cur.execute(
        """
        SELECT class_id FROM classes
        WHERE batch_year=%s AND department=%s AND year=%s AND section=%s
        """,
        (batch_year, department, year, SECTION_PLACEHOLDER),
    )
    return cur.fetchone()[0]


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
def process_directory(
    dir_path: Path,
    conn,
    dry_run: bool,
    no_face_log: list[str],
) -> dict:
    """
    Recursively walk dir_path, process all image files, enroll valid students.
    Returns counts dict.
    """
    counts = {"total": 0, "enrolled": 0, "skipped_exists": 0, "no_face": 0, "error": 0}

    print(f"{'='*60}")
    print(f"Scanning: {dir_path}")
    print(f"{'='*60}")

    image_files = [
        p for p in sorted(dir_path.rglob("*"))
        if p.is_file() and p.suffix.lower() in VALID_EXTENSIONS
    ]
    print(f"Found {len(image_files)} image files.\n")

    for img_path in image_files:
        roll_no = parse_roll_no(img_path.stem)

        class_info = extract_class_info(roll_no)
        if class_info is None:
            # Not a recognisable roll number — skip silently
            continue

        counts["total"] += 1
        batch_year, department, year = class_info

        # Extract embedding from disk image
        embedding = extract_embedding_from_path(img_path)
        if embedding is None:
            print(f"  [NO FACE] {roll_no}  ({img_path.name})")
            counts["no_face"] += 1
            no_face_log.append(f"{roll_no}\t{img_path.parent.name}\t{img_path.name}")
            continue

        if dry_run:
            print(f"  [DRY-RUN] {roll_no} — {department} year {year} — embedding OK")
            counts["enrolled"] += 1
            continue

        # Write to DB
        cur = conn.cursor()
        try:
            class_id = get_or_create_class(cur, batch_year, department, year)
            inserted = insert_student(cur, roll_no, class_id, embedding)
            conn.commit()

            if inserted:
                print(f"  [OK] {roll_no} — {department} year {year}")
                counts["enrolled"] += 1
            else:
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
        description="Enroll students from extracted photo folders into the attendance DB."
    )
    parser.add_argument(
        "--dir",
        dest="dirs",
        action="append",
        required=True,
        metavar="PATH",
        help="Path to a folder of student photos (searched recursively). Repeat for multiple folders.",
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

    for d in args.dirs:
        dir_path = Path(d)
        if not dir_path.is_dir():
            print(f"[SKIP] {d} — not a directory or does not exist.")
            continue
        counts = process_directory(dir_path, conn, args.dry_run, no_face_log)
        for key in totals:
            totals[key] += counts[key]

    if conn:
        conn.close()

    # Write no_face report
    if no_face_log:
        report_path = Path(__file__).parent / "no_face.txt"
        with open(report_path, "w") as f:
            f.write("roll_no\tfolder\tfilename\n")
            f.write("\n".join(no_face_log))
            f.write("\n")
        print(f"No-face report written to: {report_path}")

    # Final summary
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"  Total photos processed: {totals['total']}")
    if args.dry_run:
        print(f"  Face detected:          {totals['enrolled']}")
    else:
        print(f"  Enrolled (new):         {totals['enrolled']}")
        print(f"  Skipped (existed):      {totals['skipped_exists']}")
    print(f"  No face detected:       {totals['no_face']}")
    print(f"  Errors:                 {totals['error']}")
    print("=" * 60)

    if args.dry_run:
        print("\nRe-run without --dry-run to write to the database.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user.")
        sys.exit(1)
