# CLAUDE.md — Facial Recognition Attendance System

---

## 1. Project Purpose

A session-based attendance system for an academic institution.

**How it works:**
1. A faculty member starts an attendance session for their assigned subject/class.
2. Students mark attendance by scanning the faculty member's face — proving physical co-location rather than just claiming to be present.
3. The browser captures a JPEG frame and sends it to the backend. The backend runs InsightFace buffalo_l server-side, extracts a 512-dim ArcFace embedding, and discards the image immediately. No biometric images are stored or transmitted.

This design prevents both proxy attendance (another student claiming presence) and ghost attendance (marking without being in the room).

---

## 2. Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend framework | FastAPI (Python) |
| Database | PostgreSQL + pgvector extension |
| Vector similarity search | pgvector HNSW indexes, cosine distance (`<=>`) |
| ORM / DB access | SQLAlchemy raw `text()` SQL only — ORM models dropped (Phase 1 cleanup) |
| Schema migrations | Alembic |
| Authentication | Passwordless JWT (HS256), facial recognition only |
| Frontend | Vanilla JS, HTML, CSS — served statically |
| Face recognition (server) | InsightFace buffalo_l (ONNX), 512-dim ArcFace embeddings |
| Connection pooling | SQLAlchemy pool: 20 base + 40 overflow |
| Rate limiting | In-memory (process-local); to be replaced with Redis in Phase 3 |
| Backend hosting | Render |
| Frontend hosting | Netlify |
| Database hosting | Cloud PostgreSQL |

---

## 3. Folder Structure

```
attendance_system/
├── CLAUDE.md                        # This file
├── AUDIT.md                         # Full codebase audit (2026-03-30)
├── SESSION_LOG.md                   # Log of work done per session
├── Database/
│   ├── schema.sql                   # Canonical V2 DB schema (source of truth)
│   ├── new_schema.py                # Python script to apply schema directly
│   ├── enroll_students.py           # CLI enrollment tool — reads zip files, extracts ArcFace embeddings, populates students table
│   ├── populate_students.py         # Legacy enrollment script (file-system based; superseded by enroll_students.py)
│   ├── populate_students_deepface.py# Synthetic data generator (DeepFace embeddings)
│   └── setup_db.sh                  # Shell script to bootstrap local DB
└── Prototype/
    ├── backend/
    │   ├── alembic.ini
    │   ├── alembic/
    │   │   └── versions/
    │   │       └── migrate_to_prod_schema.py  # Main V2 migration (HNSW indexes missing — known issue)
    │   └── app/
    │       ├── main.py              # FastAPI app entry point; CORS config; router registration
    │       ├── config.py            # Env vars: DATABASE_URL, JWT_SECRET, FRONTEND_URL
    │       ├── database.py          # SQLAlchemy engine + session factory (connection pooling) — keep this
    │       ├── core/
    │       │   └── security.py      # JWT creation, decoding, get_current_user dependency
    │       ├── middleware/
    │       │   └── rate_limiter.py  # In-memory rate limiter (process-local, not production-safe)
    │       ├── models/              # DROPPED — ORM models deleted (Phase 1 cleanup, 2026-04-04)
    │       ├── schemas/             # Pydantic request/response schemas (token only — V1 schemas deleted)
    │       │   └── token.py
    │       ├── services/
    │       │   ├── face_service.py           # InsightFace buffalo_l singleton + extract_embedding(image_bytes)
    │       │   ├── session_service_new.py    # Session logic (start/end/query + class_id helper)
    │       │   ├── attendance_service_new.py # Attendance logic (mark/query)
    │       │   ├── faculty_service.py        # Faculty face verification, assignment queries
    │       │   └── student_service.py        # Student login (embedding similarity)
    │       └── api/endpoints/
    │           ├── auth_v2.py       # POST /api/v2/auth/login (student + faculty)
    │           ├── session_v2.py    # POST /api/v2/sessions/start|end, GET /active, GET /faculty/assignments
    │           └── attendance_v2.py # POST /api/v2/attendance/mark, GET /session/{id}, GET /student
    └── frontend/
        ├── index_v2.html            # Landing page — single Login button
        ├── login_v2.html            # Login page (facial recognition)
        ├── faculty_dashboard_v2.html
        ├── student_dashboard_v2.html
        ├── mark_attendance_v2.html
        ├── view_session_attendance_v2.html
        ├── view_attendance_student_v2.html
        └── static/
            ├── api-v2.js            # V2 API client functions
            ├── script.js            # Shared JS: face-api.js loading, auto-logout timer
            └── style.css
```

---

## 4. Current State

**Phase 0 is complete.** All 6 critical bugs identified in the audit have been fixed.
**Phase 1 is complete.** All V1 code has been deleted. Only V2 remains.
**Phase 2 (ArcFace migration) is complete (2026-04-01).** All 12 steps done.
**All required packages installed** in `Prototype/backend/venv`: insightface 0.7.3, onnxruntime 1.24.4, opencv-python-headless 4.13.0.92, python-multipart 0.0.22.

### Database Schema (V2 — 7 tables)
```
classes          (class_id, batch_year, department, year, section)
students         (roll_no PK, class_id FK, student_face_embedding vector(512), student_name VARCHAR(100) nullable)
faculty          (faculty_id PK, department, faculty_face_embedding vector(512), faculty_name VARCHAR(100) nullable)
subjects         (subject_id PK, subject_name)
faculty_assignments (assign_id PK, faculty_id FK, subject_id FK, class_id FK, total_sessions)
active_sessions  (session_id PK, assign_id FK, session_date, started_at, ended_at, is_active)
attendance       (attendance_id PK, roll_no FK, session_id FK, marked_at)
                  UNIQUE (roll_no, session_id)
```
Note: `student_name` and `faculty_name` columns added in Phase 1 cleanup (nullable — names populated separately via CSV).

---

## 5. What Was Changed in Phase 0 and Why

### Bug 1 — CORS wildcard + credentials
- **File:** `app/main.py:26`
- **Was:** `allow_origins=["*"]` with `allow_credentials=True`
- **Now:** `allow_origins=list(origins)` — passes the explicitly defined set of allowed origins
- **Why:** Wildcard + credentials is invalid per the CORS spec. Browsers reject such requests. The correct `origins` set was already built on lines 13–22 but was never used.

### Bug 2 — Student-class mismatch not validated
- **Files:** `app/api/endpoints/attendance_v2.py`, `app/services/session_service_new.py`
- **Was:** `mark_attendance` verified faculty face but never checked the student's class
- **Now:** After face verification, the endpoint calls `get_session_class_id()` and compares it to `current_user["class_id"]` from the JWT. Raises HTTP 403 on mismatch.
- **Added:** `get_session_class_id(db, session_id)` helper in `session_service_new.py`
- **Why:** Without this check, a student from class A could mark attendance in class B's active session by scanning the correct faculty face. This broke the core trust model of the system.

### Bug 3 — `total_sessions` double-increments on restart
- **File:** `app/services/session_service_new.py:44`
- **Was:** `total_sessions` incremented after both new session creation and session reactivation
- **Now:** Increment only runs in the new-session branch; reactivation path does not touch the counter
- **Why:** Restarting an ended session was inflating the counter, causing drift from reality over time.

### Bug 4 — TOCTOU race in session start
- **File:** `app/services/session_service_new.py:13`
- **Was:** SELECT check then INSERT — two concurrent requests could both pass the check and race to insert
- **Now:** Single atomic `INSERT ... ON CONFLICT (assign_id, session_date) DO NOTHING RETURNING ...`; inspects the existing row only if the insert was a no-op
- **Why:** The race caused an unhandled `IntegrityError` (HTTP 500) instead of the intended `ValueError`/409.

### Bug 5 — TOCTOU race in attendance marking
- **File:** `app/services/attendance_service_new.py:14`
- **Was:** SELECT check then INSERT — same race pattern; duplicate would surface as unhandled 500
- **Now:** `INSERT ... ON CONFLICT (roll_no, session_id) DO NOTHING RETURNING ...`; raises `ValueError` if result is empty (cleanly caught as 409 by the endpoint)
- **Why:** Concurrent duplicate mark-attendance requests would bypass the check and hit the DB constraint, returning a raw 500 to the student.

### Bug 6 — Auto-logout redirect + timer mismatch
- **File:** `Prototype/frontend/static/script.js:53`
- **Was:** Redirect to `login.html` (V1 page); timers at 35 min logout / 30 min warning
- **Now:** Redirect to `login_v2.html`; timers corrected to 30 min logout / 25 min warning
- **Why:** V2 users were sent to the wrong login flow after timeout. The 35 min client timer also exceeded the 30 min server JWT expiry, meaning requests during the 30–35 min window would fail with 401 before the client logout triggered.

---

## 5b. What Was Changed in Phase 1

### V1 deletion — backend (2026-03-30)
- **Removed routers from `main.py`:** `auth`, `admin`, `attendance`, `session` (V1); also removed `/users/me` endpoint and `UserSchema` import
- **Cleared `__init__.py` files:** `api/endpoints/__init__.py` and `services/__init__.py` — V1 imports removed
- **Deleted 15 backend files:** 4 endpoint modules, 3 services, 3 ORM models, 1 model stub, 4 schemas
- **Fixed `models/__init__.py`:** cleared imports of deleted V1 model modules
- **Fixed `core/security.py`:** removed unused `DBUser` import from deleted `models/user.py`; updated `tokenUrl` from `/api/auth/login-with-face` to `/api/v2/auth/login`

### V1 deletion — frontend (2026-03-30)
- **Deleted 10 HTML pages:** `login`, `index`, `faculty_dashboard`, `student_dashboard`, `mark_attendance_faculty_scan`, `mark_attendance_student_scan`, `view_attendance_faculty`, `view_attendance_student`, `manual_attendance`, `test_auto_logout`
- **Fixed `index_v2.html`:** removed V1 version card and "Login V1" button
- **Fixed `faculty_dashboard_v2.html`:** logout button and JS redirect corrected to `login_v2.html`
- **Fixed `student_dashboard_v2.html`:** logout button and JS redirect corrected to `login_v2.html`
- **Updated `sw.js`:** service worker cache list updated from V1 pages to V2 pages; cache name bumped to `v4`

### Result
- ~1900 lines of dead code removed across 25 files
- App starts clean: `uvicorn app.main:app` — no import errors, no warnings
- Only V2 routes are registered: `/api/v2/auth`, `/api/v2/sessions`, `/api/v2/attendance`

---

## 5c. What Was Changed in Phase 2 (2026-03-30 → 2026-04-01)

### ArcFace migration — backend
- **Created `app/services/face_service.py`:** InsightFace buffalo_l singleton (`_get_app()` double-checked lock), `extract_embedding(image_bytes)` returns `List[float]` of length 512; image never written to disk
- **Alembic migration `migrate_to_prod_schema.py`:** `vector(128)` → `vector(512)` on `students.student_face_embedding` and `faculty.face_embedding`; HNSW indexes rebuilt
- **`faculty_service.py` + `student_service.py`:** `SIMILARITY_THRESHOLD` renamed to `ARCFACE_SIMILARITY_THRESHOLD = 0.50` (conservative default; tune upward after real enrollment)
- **`auth_v2.py`:** endpoint now accepts `UploadFile image` instead of `List[float]`; calls `extract_embedding()` then discards the frame
- **`attendance_v2.py`:** endpoint now accepts `UploadFile image` + `Form session_id` instead of JSON; same discard pattern
- **ORM models `student.py` + `faculty.py`:** `Vector(128)` → `Vector(512)`
- **`Database/populate_students.py`:** replaced `face_recognition` import with `cv2` + `insightface`; `generate_face_embedding()` now uses buffalo_l singleton producing 512-dim embeddings

### ArcFace migration — frontend
- **`script.js`:** removed `loadFaceApiModels()` and `getFaceEmbedding()`; added `captureFrameAsBlob()` (draws video frame to canvas, returns JPEG `Blob`)
- **`api-v2.js`:** `loginWithFaceV2(imageBlob)` and `markAttendanceV2(sessionId, imageBlob)` now send `FormData` instead of JSON
- **`login_v2.html` + `mark_attendance_v2.html`:** removed `<script>` tags loading `face-api.min.js`

### Frontend bug fixes (2026-04-01, commit `9d38ea9`)
- **`sw.js`:** cache bumped `v4` → `v5` — fixes "faceapi is not defined" caused by browsers serving old cached `script.js` (pre-Phase 2) from the v4 cache
- **`view_session_attendance_v2.html` + `view_attendance_student_v2.html`:** added missing `script.js` load — `API_BASE_URL` was `undefined`, silently breaking all API calls on those pages
- **`index_v2.html` + `script.js`:** corrected stale "35 minutes" text to "30 minutes"
- **Deleted `mark_attendance_faculty_scan.html.backup`:** V1 leftover missed in Phase 1; contained live `faceapi.*` calls
- **`package.json`:** removed `face-api.js` dependency; deleted `package-lock.json` (static frontend, no npm build)

---

## 6. Full Project Plan

### Execution Order
```
Phase 1 (architecture cleanup)
  → Phase 2a (enrollment CLI)
    → Phase 3.1 (admin role in JWT) → Phase 2b (missing APIs)
      → Phase 3.2 + 3.3 (full security hardening)
        → Phase 4 (production readiness)
          → Phase 5 (UX completions)
```

---

### Phase 1 — Architecture Cleanup

| # | Task | Status |
|---|---|---|
| 1.1 | ~~Delete all V1 endpoints, models, services, frontend pages~~ | Done (2026-03-30) |
| 1.2 | Drop ORM models — delete all 8 files in `app/models/` | Done (2026-04-04) |
| 1.3 | Add `student_name VARCHAR(100)` nullable to `students` table | Done (2026-04-04) |
| 1.4 | Add `faculty_name VARCHAR(100)` nullable to `faculty` table | Done (2026-04-04) |
| 1.5 | ~~Fix HNSW indexes missing from Alembic migration~~ | Done — indexes were already present in `migrate_to_prod_schema.py` (lines 105, 108); the "missing" note was incorrect |

---

### Phase 2a — Student Enrollment CLI

**Goal:** Populate the `students` table from the institution's zip archives of student photos.

**Zip file inventory** (all in `Prototype/backend/data/`):

| File | Students | Structure | Status |
|---|---|---|---|
| `2022 LE Photos.zip` | 72 | flat: `2022 LE Photos/ROLLNO.jpg` | Ready |
| `2022.zip` | ~500 | Contains RAR files — **cannot process directly** | Manual extraction needed |
| `2023 Students Photos for WINGS AI.zip` | ~635 | `2023 students photos/BRANCH/ROLLNO.jpg` | Ready |
| `2024 Batch Photos for WINGS AI (2).zip` | ~704 | `2024 Batch Photos/BRANCH/ROLLNO.jpg` | Ready |
| `2025 Photos for WINGS AI (1).zip` | ~709 | `Uploaded Copy/25_DEPT_Photos/ROLLNO.jpg` | Ready |

**`2022.zip` issue:** The zip contains `.rar` archives (one per department/section), not individual image files. Python's `zipfile` module cannot open RAR format. To enroll the 2022 batch: extract the zip, then extract each RAR manually (using `unrar` or 7-zip), and place the resulting image folders in `Prototype/backend/data/2022_extracted/`. Then re-run the CLI pointing at that folder or a re-zipped version.

**CLI usage:**
```bash
cd Database
python enroll_students.py \
  --zip "../Prototype/backend/data/2023 Students Photos for WINGS AI.zip" \
  --zip "../Prototype/backend/data/2024 Batch Photos for WINGS AI (2).zip" \
  --zip "../Prototype/backend/data/2025 Photos for WINGS AI (1).zip" \
  --zip "../Prototype/backend/data/2022 LE Photos.zip" \
  [--names names.csv]     # optional: CSV with roll_no,name columns
  [--db-url postgresql://...]  # or set DATABASE_URL env var
  [--dry-run]             # report what would happen without writing to DB
```

**Roll number → class mapping:**
- `roll_no[:2]` = batch year suffix (23 → 2023)
- `roll_no[6]` = section letter (A, B, C…)
- `roll_no[7:9]` = dept code: 05=CSE, 04=ECE, 02=EEE, 12=IT, 66=AIML
- Year computed as `current_year − batch_year + 1`, clamped 1–4

**Design:**
- Reads zips entirely in-memory — no temp files written to disk
- `INSERT ... ON CONFLICT (roll_no) DO NOTHING` — safe to re-run
- `student_name` populated from `--names` CSV if provided; NULL otherwise
- Reports: total photos / enrolled / skipped (already exists) / no-face-detected

| # | Task | Status |
|---|---|---|
| 2a.1 | Write `Database/enroll_students.py` | Done (2026-04-04) |
| 2a.2 | Run enrollment on all ready zip files | Pending |
| 2a.3 | Enroll 2022 batch after manual RAR extraction | Pending (manual step) |

---

### Phase 2b — Missing Core APIs

| # | Endpoint | Notes | Status |
|---|---|---|---|
| 2b.1 | `POST /api/v2/admin/enroll-student` | Upload image → extract embedding → insert student. Requires admin role (Phase 3.1 first) | Pending |
| 2b.2 | `POST /api/v2/admin/enroll-faculty` | Same for faculty | Pending |
| 2b.3 | `POST/GET/DELETE /api/v2/admin/assignments` | Timetable CRUD | Pending |
| 2b.4 | `GET /api/v2/attendance/percentage` | Per-subject % for a student (attended / total_sessions) | Pending |
| 2b.5 | `GET /api/v2/sessions/history` | Past sessions list for faculty | Pending |

---

### Phase 3 — Security Hardening

**Priority note:** Phase 3.1 (admin role) must happen before Phase 2b APIs are built — they need the role guard. Phase 3.2 + 3.3 should be done before any real-user deployment.

| # | Task | Notes | Status |
|---|---|---|---|
| 3.1 | Admin role in JWT | Add `role` claim to token; guard all `/api/v2/admin/*` routes with role check | Pending |
| 3.2 | HttpOnly cookies | Replace `localStorage` JWT with `Set-Cookie` + `/api/v2/auth/logout`. **XSS risk** — any frontend vulnerability leaks all tokens from localStorage | Pending |
| 3.3 | Redis rate limiter | Replace `rate_limiter.py` (process-local dict). Render runs multiple instances — each has its own counter, making the current limiter trivially bypassed by routing requests across instances | Pending |

---

### Phase 4 — Production Readiness

| # | Task | Notes | Status |
|---|---|---|---|
| 4.1 | Startup validation | Fail fast on boot if `JWT_SECRET` or `DATABASE_URL` missing — crash immediately, not mid-request | Pending |
| 4.2 | Structured JSON logging | Replace all `print()` with structured logger; every endpoint logs roll_no + latency + outcome | Pending |
| 4.3 | Threshold calibration | After real enrollment: log genuine-pair scores, set threshold at `mean − 2 std dev`. Current 0.50 is conservative — push upward once data is available | Pending |
| 4.4 | pytest suite | Full V2 endpoint coverage — auth, session, attendance, edge cases (wrong class, duplicate mark, ended session) | Pending |
| 4.5 | Locust load test | Target: 500 concurrent students marking attendance simultaneously | Pending |

---

### Phase 5 — UX Completions

| # | Task | Notes | Status |
|---|---|---|---|
| 5.1 | Names on dashboards | Show `student_name` / `faculty_name` on dashboards. Blocked on Phase 1.3/1.4 schema columns | Pending |
| 5.2 | Attendance % with risk indicator | Per-subject percentage with `< 75%` flagged red on student dashboard | Pending |
| 5.3 | Live attendance count | Faculty dashboard updates count during active session (polling or SSE) | Pending |
| 5.4 | Admin manual override | Faculty/admin can manually add or remove an attendance record | Pending |

---

### Phase 2 — ArcFace Migration (**COMPLETE** — 2026-04-01)

**Architecture shift:** Browser captures raw JPEG → sent to backend → InsightFace buffalo_l extracts 512-dim ArcFace embedding → image discarded immediately. No photo stored at any point.

| Step | Description | Commit |
|------|-------------|--------|
| 1 | Add `insightface`, `onnxruntime`, `opencv-python-headless`, `python-multipart` to `requirements.txt` | 6463809 |
| 2 | Create `app/services/face_service.py` — InsightFace singleton + `extract_embedding(image_bytes)` | b102b95 |
| 3 | Alembic migration: `vector(128)` → `vector(512)` + rebuild HNSW indexes; update `schema.sql` | 812b04d |
| 4 | Update `SIMILARITY_THRESHOLD` → `ARCFACE_SIMILARITY_THRESHOLD = 0.50` in both services | 3d2e3b3 |
| 5 | `auth_v2.py`: accept `UploadFile` image instead of `List[float]` embedding | 2bedc04 |
| 6 | `attendance_v2.py`: accept `UploadFile` image + `Form` session_id | b385c54 |
| 7 | `script.js`: remove `loadFaceApiModels()` + `getFaceEmbedding()`; add `captureFrameAsBlob()` | ba51bfa |
| 8 | `api-v2.js`: `loginWithFaceV2` and `markAttendanceV2` send `FormData` instead of JSON | 74d1be7 |
| 9 | `login_v2.html` and `mark_attendance_v2.html`: removed face-api.min.js `<script>` tags | 2c456df |
| 10 | ORM models: `Vector(128)` → `Vector(512)` | 2f39309 |
| 11 | `populate_students.py`: replaced `face_recognition` with InsightFace buffalo_l | 5ab814a |
| 12 | CLAUDE.md updated | 2326034 |

**Threshold note:** `ARCFACE_SIMILARITY_THRESHOLD = 0.50` — conservative default. Calibrate upward after real enrollment testing (Phase 4.3). Genuine pairs with buffalo_l typically score 0.55–0.80.

---

## 7. Rules for Claude

1. **Commit after every fix or feature.** After completing any bug fix or feature addition, run a `git commit` with a clear message before moving on.

2. **Feel free to use git commands.** `git status`, `git diff`, `git log`, `git commit`, `git branch` — use them freely and proactively to understand state and record progress.

3. **One bug or feature at a time. Never batch.** Complete, test, and commit one thing before starting the next. Do not group multiple fixes into one pass.

4. **Before marking any deletion complete, grep the entire codebase.** Check for every import, `__init__.py` re-export, and string reference to the deleted symbol. Do not commit until the grep is clean.

5. **After every database migration, immediately verify the schema change on the live DB.** Query the actual column types and indexes — do not rely on Alembic's exit code alone.

6. **Follow the execution order in Section 6.** Do not start Phase 2b APIs before Phase 3.1 (admin role) is in place. Do not deploy to real users before Phase 3.2 (HttpOnly cookies) is done.

7. **Proactively flag issues, gaps, and better approaches.** When you notice something wrong, incomplete, or improvable — say it immediately without waiting to be asked. Act as a collaborator, not just an executor.

8. **Do not change `ARCFACE_SIMILARITY_THRESHOLD` without real enrollment data.** 0.50 is the calibration baseline. Threshold changes require genuine-pair score distribution data from Phase 4.3.
