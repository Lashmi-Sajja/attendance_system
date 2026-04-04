"""
Faculty enrollment CLI — scrapes BVRIT Hyderabad faculty pages and enrolls into DB.

Usage:
    cd Database
    source ../Prototype/backend/venv/bin/activate
    python enroll_faculty.py --url <faculty-page-url> --dept <DEPT> [--dry-run] [--db-url <url>]

Examples:
    python enroll_faculty.py --url https://bvrithyderabad.edu.in/computer-science-and-engineering/faculty/ --dept CSE
    python enroll_faculty.py --url https://bvrithyderabad.edu.in/basic-sciences-and-humanities/faculty/ --dept BSH
    python enroll_faculty.py --url https://bvrithyderabad.edu.in/electronics-and-communication-engineering/faculty/ --dept ECE
    python enroll_faculty.py --url https://bvrithyderabad.edu.in/cse-artificial-intelligence-and-machine-learning/faculty/ --dept AIML
    python enroll_faculty.py --url https://bvrithyderabad.edu.in/electrical-and-electronics-engineering/faculty/ --dept EEE

What it does:
  1. Fetches the faculty page HTML (no JavaScript needed — data is in raw HTML)
  2. Parses each faculty card: name, designation, JNTU ID, photo URL
  3. Downloads the photo, runs InsightFace buffalo_l to extract a 512-dim ArcFace embedding
  4. Inserts into the faculty table (skips if jntu_id already exists)
  5. Writes a no_face_faculty.txt report for photos where no face was detected
"""

import argparse
import io
import os
import re
import sys
import time

import requests
from bs4 import BeautifulSoup

# ── Path setup so we can import from the backend app ──────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.join(SCRIPT_DIR, "..", "Prototype", "backend")
sys.path.insert(0, BACKEND_DIR)

from dotenv import load_dotenv
load_dotenv(os.path.join(BACKEND_DIR, ".env"))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from pgvector.psycopg2 import register_vector
import psycopg2

from app.services.face_service import extract_embedding


# ── Scraping ───────────────────────────────────────────────────────────────────

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}


def scrape_faculty_page(url: str) -> list[dict]:
    """
    Fetch the faculty page and return a list of dicts:
      { name, designation, jntu_id, photo_url }
    """
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    results = []
    boxes = soup.find_all("div", class_="elementor-image-box-wrapper")

    for box in boxes:
        # ── Photo URL ────────────────────────────────────────────────────────
        # Real URL is in data-src (lazy loading); fallback to noscript img src
        img_tag = box.find("img")
        photo_url = None
        if img_tag:
            photo_url = img_tag.get("data-src") or img_tag.get("src")
            # If still a placeholder gif, try the noscript tag
            if not photo_url or "data:image" in photo_url:
                noscript = box.find("noscript")
                if noscript:
                    ns_soup = BeautifulSoup(noscript.decode_contents(), "html.parser")
                    ns_img = ns_soup.find("img")
                    if ns_img:
                        photo_url = ns_img.get("src")

        # ── Name ─────────────────────────────────────────────────────────────
        title_tag = box.find("h6", class_="elementor-image-box-title")
        name = title_tag.get_text(strip=True) if title_tag else None

        # ── Designation + JNTU ID ─────────────────────────────────────────────
        desc_tag = box.find("p", class_="elementor-image-box-description")
        designation = None
        jntu_id = None
        if desc_tag:
            # The <p> contains: "Designation<br>JNTUH ID: XXXX"
            raw = desc_tag.decode_contents()
            parts = re.split(r"<br\s*/?>", raw, flags=re.IGNORECASE)
            designation = BeautifulSoup(parts[0], "html.parser").get_text(strip=True)
            for part in parts[1:]:
                text_part = BeautifulSoup(part, "html.parser").get_text(strip=True)
                match = re.search(r"JNTUH?\s*ID\s*[:\s]+(.+)", text_part, re.IGNORECASE)
                if match:
                    jntu_id = match.group(1).strip()
                    break

        if not name or not jntu_id or not photo_url:
            # Skip incomplete entries (e.g. section headers, empty boxes)
            continue

        results.append({
            "name": name,
            "designation": designation,
            "jntu_id": jntu_id,
            "photo_url": photo_url,
        })

    return results


def download_image(url: str) -> bytes | None:
    """Download photo bytes. Returns None on failure."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        return resp.content
    except Exception as e:
        print(f"    [WARN] Could not download {url}: {e}")
        return None


# ── Database ───────────────────────────────────────────────────────────────────

def get_engine(db_url: str):
    engine = create_engine(db_url, pool_pre_ping=True)
    # Register pgvector adapter
    with engine.connect() as conn:
        raw = conn.connection.connection
        register_vector(raw)
    return engine


def enroll_faculty_member(db, faculty: dict, dept: str, dry_run: bool) -> str:
    """
    Insert one faculty member. Returns: 'enrolled' | 'skipped' | 'no_face'
    """
    jntu_id = faculty["jntu_id"]
    name = faculty["name"]
    photo_url = faculty["photo_url"]

    # Check if already enrolled
    existing = db.execute(
        text("SELECT faculty_id FROM faculty WHERE jntu_id = :jid"),
        {"jid": jntu_id}
    ).fetchone()
    if existing:
        return "skipped"

    # Download photo
    image_bytes = download_image(photo_url)
    if not image_bytes:
        return "no_face"

    # Extract embedding
    try:
        embedding = extract_embedding(image_bytes)
    except Exception as e:
        print(f"    [WARN] Embedding failed for {name}: {e}")
        return "no_face"

    if embedding is None:
        return "no_face"

    if dry_run:
        print(f"    [DRY-RUN] Would enroll: {name} | {jntu_id} | {dept}")
        return "enrolled"

    db.execute(text("""
        INSERT INTO faculty (faculty_name, department, jntu_id, faculty_face_embedding)
        VALUES (:name, :dept, :jntu_id, :embedding)
    """), {
        "name": name,
        "dept": dept,
        "jntu_id": jntu_id,
        "embedding": embedding,
    })
    db.commit()
    return "enrolled"


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Enroll faculty from BVRIT faculty page")
    parser.add_argument("--url", required=True, help="Faculty page URL")
    parser.add_argument("--dept", required=True, help="Department name (e.g. CSE, ECE, BSH)")
    parser.add_argument("--db-url", default=os.getenv("DATABASE_URL"), help="PostgreSQL connection URL")
    parser.add_argument("--dry-run", action="store_true", help="Parse and print without writing to DB")
    args = parser.parse_args()

    if not args.db_url:
        print("ERROR: No database URL. Set DATABASE_URL in .env or pass --db-url")
        sys.exit(1)

    print(f"Fetching: {args.url}")
    faculty_list = scrape_faculty_page(args.url)
    print(f"Found {len(faculty_list)} faculty entries\n")

    if not faculty_list:
        print("No faculty found. Check the URL.")
        sys.exit(1)

    engine = get_engine(args.db_url)
    Session = sessionmaker(bind=engine)
    db = Session()

    counts = {"enrolled": 0, "skipped": 0, "no_face": 0}
    no_face_list = []

    for i, faculty in enumerate(faculty_list, 1):
        print(f"[{i}/{len(faculty_list)}] {faculty['name']} | {faculty['jntu_id']}")
        status = enroll_faculty_member(db, faculty, args.dept, args.dry_run)
        counts[status] += 1
        if status == "enrolled":
            print(f"    -> enrolled")
        elif status == "skipped":
            print(f"    -> skipped (already in DB)")
        elif status == "no_face":
            print(f"    -> no face detected")
            no_face_list.append(f"{faculty['jntu_id']} | {faculty['name']} | {faculty['photo_url']}")
        # Small delay to be polite to the server
        time.sleep(0.3)

    db.close()

    # Write no-face report
    report_path = os.path.join(SCRIPT_DIR, "no_face_faculty.txt")
    if no_face_list:
        with open(report_path, "a") as f:
            f.write(f"\n# {args.dept} — {args.url}\n")
            f.write("\n".join(no_face_list) + "\n")
        print(f"\nNo-face report written to: {report_path}")

    print(f"\n{'='*50}")
    print(f"Department : {args.dept}")
    print(f"Enrolled   : {counts['enrolled']}")
    print(f"Skipped    : {counts['skipped']} (already existed)")
    print(f"No face    : {counts['no_face']}")
    print(f"Total      : {len(faculty_list)}")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
