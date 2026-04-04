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
| Rate limiting | Redis-backed fixed-window per IP (falls back to in-memory if `REDIS_URL` unset) |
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
├── run.sh                           # Start backend + frontend locally (Ctrl+C stops both)
├── Database/
│   ├── schema.sql                   # Canonical V2 DB schema (source of truth)
│   ├── new_schema.py                # Python script to apply schema directly
│   ├── enroll_students.py           # CLI: enroll students from extracted photo folders
│   ├── enroll_faculty.py            # CLI: scrape BVRIT faculty pages + enroll via InsightFace
│   ├── run_enroll_faculty.sh        # Runs enroll_faculty.py for all 5 departments
│   ├── no_face_faculty.txt          # Report of faculty photos where no face was detected
│   ├── populate_students.py         # Legacy enrollment script (superseded by enroll_students.py)
│   ├── populate_students_deepface.py# Synthetic data generator (DeepFace embeddings)
│   └── setup_db.sh                  # Shell script to bootstrap local DB
└── Prototype/
    ├── backend/
    │   ├── alembic.ini
    │   ├── alembic/
    │   │   └── versions/
    │   │       └── migrate_to_prod_schema.py  # Main V2 migration
    │   └── app/
    │       ├── main.py              # FastAPI entry point; CORS; startup validation; request logging middleware
    │       ├── config.py            # Env vars: DATABASE_URL, JWT_SECRET, FRONTEND_URL, COOKIE_SECURE
    │       ├── database.py          # SQLAlchemy engine + session factory (connection pooling)
    │       ├── core/
    │       │   ├── security.py      # JWT creation, decoding, get_current_user (reads HttpOnly cookie)
    │       │   └── logging_config.py# Configures pythonjsonlogger — structured JSON output
    │       ├── middleware/
    │       │   └── rate_limiter.py  # Redis-backed rate limiter; in-memory fallback if REDIS_URL unset
    │       ├── models/              # DROPPED — ORM models deleted (Phase 1 cleanup, 2026-04-04)
    │       ├── schemas/             # Pydantic request/response schemas
    │       │   └── token.py
    │       ├── services/
    │       │   ├── face_service.py           # InsightFace buffalo_l singleton + extract_embedding(image_bytes)
    │       │   ├── session_service_new.py    # Session logic (start/end/query + class_id helper)
    │       │   ├── attendance_service_new.py # Attendance logic (mark/query)
    │       │   ├── faculty_service.py        # Faculty face verification, assignment queries
    │       │   ├── student_service.py        # Student login (embedding similarity)
    │       │   └── admin_service.py          # Admin: enroll, subjects, assignments CRUD
    │       └── api/endpoints/
    │           ├── auth_v2.py       # POST /login (sets HttpOnly cookie), POST /logout
    │           ├── session_v2.py    # POST /start|end, GET /active, /history, /faculty/assignments
    │           ├── attendance_v2.py # POST /mark, GET /session/{id}, /student, /percentage
    │           └── admin_v2.py      # POST /enroll-student|faculty, CRUD /subjects|assignments
    └── frontend/
        ├── index_v2.html            # Landing page — single Login button
        ├── login_v2.html            # Login page (facial recognition)
        ├── faculty_dashboard_v2.html
        ├── student_dashboard_v2.html
        ├── mark_attendance_v2.html
        ├── view_session_attendance_v2.html
        ├── view_attendance_student_v2.html
        └── static/
            ├── api-v2.js            # V2 API client — credentials: include, no token in localStorage
            ├── script.js            # Shared JS: camera, zoom, frame capture, auto-logout timer
            └── style.css
```

---

## 4. Current State

**Phase 0 is complete.** All 6 critical bugs fixed.
**Phase 1 is complete.** All V1 code deleted. Only V2 remains.
**Phase 2 (ArcFace migration) is complete (2026-04-01).** All 12 steps done.
**Phase 2a (student enrollment) is complete (2026-04-04).** 2493 students enrolled.
**Phase 2b (missing APIs) is complete (2026-04-04).**
**Phase 3 (security hardening) is complete (2026-04-05).** HttpOnly cookies + Redis rate limiter.
**Phase 4.1 + 4.2 (production readiness) are complete (2026-04-05).**
**Faculty enrollment complete (2026-04-05).** 136 faculty across 5 departments enrolled from BVRIT website.

**Installed packages** in `Prototype/backend/venv`: insightface 0.7.3, onnxruntime 1.24.4, opencv-python-headless 4.13.0.92, python-multipart 0.0.22, redis 7.4.0, python-json-logger 4.1.0.

### Running locally
```bash
bash run.sh   # starts backend on :8000 + frontend on :8080
```

### Production env vars (Render)
```
DATABASE_URL=postgresql://...
JWT_SECRET=<strong-secret>
COOKIE_SECURE=true
REDIS_URL=redis://default:<pass>@<host>:<port>
FRONTEND_URL=https://attendance-system-wingsai-prototype.netlify.app
```

### Database Schema (V2 — 7 tables)
```
classes          (class_id, batch_year, department, year, section)
students         (roll_no PK, class_id FK, student_face_embedding vector(512), student_name VARCHAR(100) nullable)
faculty          (faculty_id PK, department, jntu_id VARCHAR(50) UNIQUE nullable, faculty_face_embedding vector(512), faculty_name VARCHAR(100) nullable, is_admin BOOLEAN)
subjects         (subject_id PK, subject_name)
faculty_assignments (assign_id PK, faculty_id FK, subject_id FK, class_id FK, total_sessions)
active_sessions  (session_id PK, assign_id FK, session_date, started_at, ended_at, is_active)
                  UNIQUE INDEX uq_active_session_per_day (assign_id, session_date) WHERE is_active = TRUE
attendance       (attendance_id PK, roll_no FK, session_id FK, marked_at)
                  UNIQUE (roll_no, session_id)
```

### Live data (as of 2026-04-05)
- **Students:** 2493 enrolled (2022 LE, 2022, 2023, 2024, 2025 batches)
- **Faculty:** 136 enrolled — CSE: 49, BSH: 32, ECE: 26, EEE: 16, AIML: 13
- **Pending:** `student_name` backfill (CSV not yet provided), `section` backfill (all currently `'TBD'`), re-enroll `23WH1A04A8`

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
| 1.2 | Drop ORM models — delete all 8 files in `app/models/` | Done (`d1b5203`) |
| 1.3 | Add `student_name VARCHAR(100)` nullable to `students` table | Done (`601005b`) |
| 1.4 | Add `faculty_name VARCHAR(100)` nullable to `faculty` table | Done (`601005b`) |
| 1.5 | ~~Fix HNSW indexes missing from Alembic migration~~ | Done — indexes were already present in `migrate_to_prod_schema.py` (lines 105, 108); the "missing" note was incorrect |

---

### Phase 2a — Student Enrollment CLI ✓ COMPLETE (2026-04-04)

**Goal:** Populate the `students` table from extracted student photo folders.

**CLI usage:**
```bash
cd Database
source ../Prototype/backend/venv/bin/activate
python enroll_students.py \
  --dir "../Prototype/backend/data/extracted" \
  [--db-url postgresql://...]  # or set DATABASE_URL in .env
  [--dry-run]
```

**Roll number → class mapping:**
- `roll_no[:2]` = batch year suffix (23 → 2023)
- `roll_no[6:8]` = dept code: 05=CSE, 04=ECE, 02=EEE, 12=IT, 66=AIML
- Year computed as `current_year − batch_year`, clamped 1–4
- Section set to `'TBD'` — backfill when section data is provided

**Enrollment result (2026-04-04):**
- 2495 photos scanned across all batches (2022 LE, 2022, 2023, 2024, 2025)
- 2493 enrolled, 1 skipped (existed), 1 no-face detected (`23WH1A04A8` — needs better photo)

**Pending:**
- Backfill `student_name` when CSV with names is available
- Backfill `section` in `classes` table when section data is provided (currently `'TBD'`)
- Re-enroll `23WH1A04A8` with a better quality photo

| # | Task | Status |
|---|---|---|
| 2a.1 | Write `Database/enroll_students.py` | Done (`5fe5970`, refactored `5282c9d`) |
| 2a.2 | Run enrollment on all photo folders | Done (2026-04-04) |
| 2a.3 | Enroll 2022 batch | Done — RARs were pre-extracted to `extracted/2022/` |

---

### Phase 2b — Missing Core APIs ✓ COMPLETE (2026-04-04)

| # | Endpoint | Notes | Status |
|---|---|---|---|
| 2b.1 | `POST /api/v2/admin/enroll-student` | Upload image → extract embedding → insert student | Done (`1f3cd9f`) |
| 2b.2 | `POST /api/v2/admin/enroll-faculty` | Same for faculty | Done (`1f3cd9f`) |
| 2b.3 | `GET/POST/DELETE /api/v2/admin/assignments` | Timetable CRUD | Done (`1f3cd9f`) |
| 2b.4 | `GET /api/v2/attendance/percentage` | Per-subject % with `at_risk` flag (< 75%) | Done (`233d474`) |
| 2b.5 | `GET /api/v2/sessions/history` | Past sessions with attendance count | Done (`cccb52f`) |

**Also added:** `GET/POST /api/v2/admin/subjects` — subject management (needed before assignments can be created).

**New files:** `app/services/admin_service.py`, `app/api/endpoints/admin_v2.py`

---

### Phase 3 — Security Hardening

**Priority note:** Phase 3.2 + 3.3 must be done before real-user deployment.

| # | Task | Notes | Status |
|---|---|---|---|
| 3.1 | Admin role in JWT | `is_admin` on `faculty` table; `require_admin` dependency; login checks faculty before student | **Done (`d2ea7f5`, `83ec932`)** |
| 3.2 | HttpOnly cookies | JWT set via `Set-Cookie` (HttpOnly); `POST /logout` clears it; all fetch calls use `credentials: include`; `COOKIE_SECURE` + `SameSite` controlled by env var | **Done (`20372ce`, `1cda9d2`)** |
| 3.3 | Redis rate limiter | Redis `INCR`+`EXPIRE` fixed-window per IP; in-memory fallback if `REDIS_URL` unset; safe across all Render instances | **Done (`c4ea7d3`)** |

---

### Phase 4 — Production Readiness

| # | Task | Notes | Status |
|---|---|---|---|
| 4.1 | Startup validation | Raises `RuntimeError` on boot if `DATABASE_URL` or `JWT_SECRET` missing | **Done (`85e3b85`)** |
| 4.2 | Structured JSON logging | `logging_config.py` + `pythonjsonlogger`; request middleware logs method/path/status/duration_ms; auth/attendance/session endpoints log key events | **Done (`85e3b85`)** |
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
