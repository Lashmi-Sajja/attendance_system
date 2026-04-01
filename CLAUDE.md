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
| ORM / DB access | SQLAlchemy (ORM models defined; V2 services use raw `text()` SQL) |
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
│   ├── populate_students.py         # Enrollment script — InsightFace buffalo_l, 512-dim embeddings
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
    │       ├── database.py          # SQLAlchemy engine + session factory (connection pooling)
    │       ├── core/
    │       │   └── security.py      # JWT creation, decoding, get_current_user dependency
    │       ├── middleware/
    │       │   └── rate_limiter.py  # In-memory rate limiter (process-local, not production-safe)
    │       ├── models/              # SQLAlchemy ORM models — defined but NOT used by services (known issue)
    │       │   ├── student.py
    │       │   ├── faculty.py
    │       │   ├── class_model.py
    │       │   ├── subject.py
    │       │   ├── faculty_assignment.py
    │       │   ├── active_session.py
    │       │   └── attendance_new.py
    │       ├── schemas/             # Pydantic request/response schemas (token only — V1 schemas deleted)
    │       │   └── token.py
    │       ├── services/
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
**Phase 2 (ArcFace migration) is complete (2026-04-01).** All 12 steps done. Manual `pip install` required before running the backend (no network in dev environment).

### Database Schema (V2 — 7 tables)
```
classes          (class_id, department, year, section)
students         (roll_no PK, class_id FK, face_embedding vector(128), ...)
faculty          (faculty_id PK, department, face_embedding vector(128), ...)
subjects         (subject_id PK, subject_name, subject_code)
faculty_assignments (assign_id PK, faculty_id FK, subject_id FK, class_id FK, total_sessions)
active_sessions  (session_id PK, assign_id FK, session_date, started_at, ended_at, is_active)
attendance       (attendance_id PK, roll_no FK, session_id FK, marked_at)
                  UNIQUE (roll_no, session_id)
```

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

## 6. Known Pending Work

### Phase 1 — Architecture Cleanup
- ~~Delete all V1 endpoints, models, services, and frontend pages~~ **Done (2026-03-30)**
- Add `student_name` and `faculty_name` columns to the schema (Alembic migration required)
- Add HNSW vector indexes to the Alembic migration (`migrate_to_prod_schema.py` is missing them)
- Decide: use SQLAlchemy ORM properly in services, or drop ORM models and use psycopg2 directly

### Phase 2 — Missing Core Features
- V2 enrollment API (`POST /api/v2/admin/enroll-student`, `POST /api/v2/admin/enroll-faculty`)
- Timetable CRUD (`POST/GET/DELETE /api/v2/admin/assignments`)
- Attendance percentage endpoint (attended / total_sessions per subject)
- Session history endpoint for faculty

### Phase 3 — Security Hardening
- Replace `localStorage` JWT storage with HttpOnly cookies + `/api/v2/auth/logout` endpoint
- Replace in-memory rate limiter with Redis-backed limiter
- Add admin role to JWT and guard enrollment/timetable endpoints

### Phase 4 — Production Readiness
- End-to-end pytest suite for all V2 endpoints
- Load testing with Locust (target: 500 concurrent students)
- Structured JSON logging on all endpoints
- Startup validation for critical env vars (`JWT_SECRET`, `DATABASE_URL`)

### Phase 5 — UX Completions
- Faculty name display on dashboards (blocked on Phase 1 schema change)
- Per-subject attendance percentage with risk indicator (< 75%)
- Live attendance count on faculty dashboard during active session
- Admin manual override for attendance

### Phase 2 — ArcFace Migration (**COMPLETE** — 2026-04-01)

**Architecture shift:** Browser now captures a raw JPEG frame and sends it to the backend. Backend runs InsightFace buffalo_l server-side, extracts 512-dim embedding, discards the image immediately. No photo is stored at any point.

**Approved 12-step plan — final status:**

| Step | Description | Status |
|------|-------------|--------|
| 1 | Add `insightface`, `onnxruntime`, `opencv-python-headless`, `python-multipart` to `requirements.txt` | Done (6463809) |
| 2 | Create `app/services/face_service.py` — InsightFace singleton + `extract_embedding(image_bytes)` | Done (b102b95) |
| 3 | Alembic migration: `vector(128)` → `vector(512)` + rebuild HNSW indexes; update `schema.sql` | Done (812b04d) |
| 4 | Update `SIMILARITY_THRESHOLD` → `ARCFACE_SIMILARITY_THRESHOLD = 0.50` in both services | Done (3d2e3b3) |
| 5 | Update `auth_v2.py`: accept `UploadFile` image instead of `List[float]` embedding | Done (2bedc04) |
| 6 | Update `attendance_v2.py`: accept `UploadFile` image + `Form` session_id | Done (b385c54) |
| 7 | Update `script.js`: remove `loadFaceApiModels()` + `getFaceEmbedding()`; add `captureFrameAsBlob()` | Done (ba51bfa) |
| 8 | Update `api-v2.js`: send `FormData` instead of JSON for login and attendance | Done (74d1be7) |
| 9 | Update `login_v2.html` and `mark_attendance_v2.html`: remove face-api.min.js | Done (2c456df) |
| 10 | Update ORM models: `Vector(128)` → `Vector(512)` | Done (2f39309) |
| 11 | Update `populate_students.py`: replace `face_recognition` with InsightFace buffalo_l | Done (5ab814a) |
| 12 | Update CLAUDE.md | Done |

**Note — manual install required before running backend:** Packages in `requirements.txt` must be installed manually (no network in dev environment):
```bash
cd Prototype/backend && source venv/bin/activate
pip install insightface onnxruntime opencv-python-headless python-multipart
```

**Threshold note:** `ARCFACE_SIMILARITY_THRESHOLD = 0.50` — marked for calibration after real enrollment testing. InsightFace buffalo_l genuine pairs typically score 0.50–0.80 cosine similarity; 0.50 is conservative and should be tuned upward once real data is available.

---

## 7. Rules for Claude

1. **Commit after every fix or feature.** After completing any bug fix or feature addition, run a `git commit` with a clear message before moving on.

2. **Feel free to use git commands.** `git status`, `git diff`, `git log`, `git commit`, `git branch` — use them freely and proactively to understand state and record progress.

3. **One bug or feature at a time. Never batch.** Complete, test, and commit one thing before starting the next. Do not group multiple fixes into one pass.

4. **The ArcFace migration is now explicitly started (2026-03-30).** All face recognition code is in scope for modification per the approved 12-step plan in Section 6. Follow the plan step by step — do not deviate from the approved approach without user confirmation.

5. **Before marking any deletion complete, grep the entire codebase.** Check for every import, `__init__.py` re-export, and string reference to the deleted symbol. Do not commit until the grep is clean.

6. **After every database migration, immediately verify the schema change on the live DB.** Query the actual column types and indexes — do not rely on Alembic's exit code alone.

7. **After completing each phase, append a summary to `docs/refactoring-log.md`.** Record what changed, why, and the commit hash(es).
