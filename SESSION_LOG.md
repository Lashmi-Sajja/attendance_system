# Session Log
**Branch:** `newsample`

---

## Session 1 — Phase 0: Critical Bug Fixes
**Date:** 2026-03-30

### What Was Done

Read and reviewed AUDIT.md. Fixed all 6 critical bugs.

| Bug | File(s) | Fix |
|-----|---------|-----|
| CORS wildcard + credentials | `main.py:26` | `allow_origins=["*"]` → `allow_origins=list(origins)` |
| Student-class mismatch not validated | `attendance_v2.py`, `session_service_new.py` | Added `get_session_class_id()` helper; endpoint now checks `current_user["class_id"]` matches session's class before marking attendance |
| `total_sessions` double-increments on restart | `session_service_new.py:44` | Moved increment inside new-session branch only |
| TOCTOU race in session start | `session_service_new.py:13` | Replaced SELECT+INSERT with atomic `INSERT ... ON CONFLICT DO NOTHING RETURNING` |
| TOCTOU race in attendance marking | `attendance_service_new.py:14` | Same atomic INSERT pattern; raises `ValueError` when RETURNING is empty |
| Auto-logout redirect + timer mismatch | `script.js:53` | Redirect → `login_v2.html`; timers corrected to 30 min logout / 25 min warning |

---

## Session 2 — Phase 1: Delete V1 Code
**Date:** 2026-03-30

### What Was Done

Full audit of all V1 files and cross-check against V2 imports. Deleted everything V1 in 4 steps + 1 fix commit.

| Step | Commit | What |
|------|--------|------|
| 1 | `abcea07` | Removed V1 router imports/registrations from `main.py`; cleared `api/endpoints/__init__.py` and `services/__init__.py` |
| 2 | `8abf7a3` | Deleted 15 V1 backend files (4 endpoints, 3 services, 3 models, 1 stub, 4 schemas) |
| 3 | `03141be` | Deleted 10 V1 frontend HTML pages |
| 4 | `c73e3be` | Fixed `login.html` refs in V2 pages; updated `sw.js` cache list to V2 pages |
| Fix | `20266ae` | Cleared V1 imports from `models/__init__.py`; removed dead `DBUser` import and fixed `tokenUrl` in `security.py` |

**Result:** ~1900 lines removed across 25 files. `uvicorn app.main:app` starts clean.

### CLAUDE.md updated: `4dbc72c`

---

## Session 3 — Phase 2: ArcFace Migration (Steps 1–9)
**Date:** 2026-03-30

### Context

Migration from face-api.js (client-side, 128-dim) to InsightFace buffalo_l (server-side, 512-dim).

**Architecture shift:**
- Before: browser runs face-api.js → 128-dim embedding → sent over network → backend compares
- After: browser captures JPEG frame → sent over network → backend runs InsightFace → 512-dim embedding → compare → image discarded immediately

**Constraints confirmed:**
- No photo storage at any point — embeddings only
- Enrollment: extract embedding on the spot, discard image
- Attendance: accept image frame from browser, extract server-side, discard frame
- Model: InsightFace buffalo_l
- Column change: `vector(128)` → `vector(512)` on both `students` and `faculty`

### Steps Completed This Session

| Step | Commit | What |
|------|--------|------|
| 1 | `6463809` | Added `insightface`, `onnxruntime`, `opencv-python-headless`, `python-multipart` to `requirements.txt` |
| 2 | `b102b95` | Created `face_service.py` — InsightFace buffalo_l singleton + `extract_embedding(image_bytes)` |
| 3 | `812b04d` | Alembic migration: `vector(128)` → `vector(512)` + HNSW indexes rebuilt; `schema.sql` updated |
| 4 | `3d2e3b3` | Renamed threshold to `ARCFACE_SIMILARITY_THRESHOLD = 0.50` in both services |
| 5 | `2bedc04` | `auth_v2.py` now accepts `UploadFile` image instead of JSON embedding |
| 6 | `b385c54` | `attendance_v2.py` now accepts `UploadFile` image + `Form` session_id |
| 7 | `ba51bfa` | `script.js`: removed `loadFaceApiModels()` + `getFaceEmbedding()`; added `captureFrameAsBlob()` |
| 8 | `74d1be7` | `api-v2.js`: `loginWithFaceV2` and `markAttendanceV2` send `FormData` instead of JSON |
| 9 | `2c456df` | `login_v2.html` and `mark_attendance_v2.html`: removed face-api.min.js `<script>` tags |

### Blocker

`pip install insightface` failed — DNS resolution failure in this environment (no outbound network). Must be installed manually:

```bash
cd Prototype/backend
source venv/bin/activate
pip install insightface onnxruntime opencv-python-headless python-multipart
```

---

## Session 4 — Phase 2: ArcFace Migration (Steps 10–12) + Frontend Bug Fixes
**Date:** 2026-04-01

### Phase 2 Completion (Steps 10–12)

| Step | Commit | What |
|------|--------|------|
| 10 | `2f39309` | ORM models: `Vector(128)` → `Vector(512)` in `student.py` and `faculty.py` |
| 11 | `5ab814a` | `populate_students.py`: replaced `face_recognition` with InsightFace buffalo_l; now produces 512-dim embeddings |
| 12 | `2326034` | `CLAUDE.md` updated: step table filled with commit hashes, status marked **COMPLETE** |

**Phase 2 is now fully complete.** All 12 steps done across Sessions 3 and 4.

### Frontend Bug Fixes (commit `9d38ea9`)

| Issue | File(s) | Fix |
|-------|---------|-----|
| "faceapi is not defined" on login — root cause | `sw.js` | SW cache was `v4` (pre-Phase 2). Browsers with old `script.js` cached (which called `faceapi.*`) got it on poor connectivity. Bumped to `v5` → forces reinstall, purges old cache. |
| `API_BASE_URL` undefined — all API calls broken | `view_session_attendance_v2.html`, `view_attendance_student_v2.html` | Both pages loaded `api-v2.js` without `script.js`. Added `script.js` load before `api-v2.js`. |
| Stale "35 minutes" text | `script.js`, `index_v2.html` | Console.log and landing page both said 35 min; actual timer is 30 min. Fixed both. |
| Leftover V1 backup file | `mark_attendance_faculty_scan.html.backup` | Missed in Phase 1. Contained live `faceapi.*` calls and a CDN `<script>` tag for face-api.min.js. Deleted. |
| Dead npm dependency | `package.json`, `package-lock.json` | `face-api.js` still listed as dependency. Removed from `package.json`; deleted `package-lock.json` (static frontend, no npm build). |

---

## Session 5 — Planning, Architecture Decisions, Phase 1 Cleanup
**Date:** 2026-04-04

### Decisions Made

| Decision | Outcome |
|---|---|
| ORM vs raw SQL | **Drop ORM models entirely.** Services already use raw `text()` SQL; pgvector operators have no clean ORM support; models had already drifted from schema. Keep `database.py` (engine + connection pool) only. |
| Threshold calibration | Keep `ARCFACE_SIMILARITY_THRESHOLD = 0.50` during testing. Calibrate upward after real enrollment data is collected. Do not change without genuine-pair score distribution data. |
| insightface install blocker | **Resolved.** All 4 packages confirmed installed in venv: insightface 0.7.3, onnxruntime 1.24.4, opencv-python-headless 4.13.0.92, python-multipart 0.0.22. |
| Student names in enrollment | `student_name` column added as nullable VARCHAR(100). CLI accepts optional `--names` CSV (`roll_no,name`). Names populated when provided; NULL otherwise. |
| 2022 batch enrollment | `2022.zip` contains `.rar` archives — Python cannot extract RAR. CLI will skip this zip and log the issue. Manual extraction needed: extract zip → extract each RAR → re-run CLI on resulting images. |
| localStorage JWT risk | Flagged as highest-priority security issue. Must fix before real-user deployment. Phase 3.2 (HttpOnly cookies) to be done before production. |
| Redis rate limiter urgency | In-memory limiter silently fails on Render multi-instance deployments. Bundled with Phase 3 — not optional. |

### Phase 1 Cleanup Completed

| Step | Commit | What |
|---|---|---|
| Drop ORM models | `d1b5203` | Deleted all 8 files from `app/models/`; fixed `alembic/env.py` (`Base.metadata` → `None`); deleted `enroll_from_zip.py` and `create_dummy_timetable.py` (V1 legacy scripts importing deleted models). App imports cleanly confirmed. |
| Fix .gitignore + untrack binaries | `6a98d59` | Added `*.rar`, `Prototype/backend/data/`, `memory/` to `.gitignore`; removed all zip/rar photo archives and Claude memory files from git tracking |
| Add name columns | `601005b` | Alembic migration `add_name_columns.py`: `student_name VARCHAR(100)` nullable on `students`, `faculty_name VARCHAR(100)` nullable on `faculty`; `schema.sql` updated; corrected false "HNSW indexes missing" note — indexes were already present in `migrate_to_prod_schema.py` |

**Next task (not yet started):** Write `Database/enroll_students.py` — the student enrollment CLI (Phase 2a)

### Full Project Plan Established
See Section 6 in CLAUDE.md for the complete phase-by-phase plan with execution order, status tracking, and notes. Replaces the previous informal pending-work list.

### CLAUDE.md updated this session
- Tech stack: ORM row updated to reflect raw SQL only
- Folder structure: removed `models/` file listing, added `enroll_students.py`
- Current state: removed stale "manual install" blocker note, updated schema to show name columns
- Section 6: replaced informal pending list with full structured plan (Phases 1–5)
- Section 7: removed stale ArcFace rule, added execution-order rule and threshold rule

---

---

## Session 6 — Phase 2a: Student Enrollment CLI
**Date:** 2026-04-04

### What Was Done

Built and ran the student enrollment CLI end-to-end. All 2494 students enrolled into the DB.

| Step | Commit | What |
|---|---|---|
| Initial CLI (zip-based) | `5fe5970` | Wrote `enroll_students.py` reading zip files in-memory. pgvector adapter registered explicitly. `no_face.txt` report added. |
| Rewrite to folder-based | `5282c9d` | Switched from `--zip` to `--dir` after discovering all photos were already extracted to `Prototype/backend/data/extracted/`. Handles messy 2022 filenames by taking `stem[:10].upper()` as roll number. Fixed dept index bug (`[7:9]` → `[6:8]`). Section set to `'TBD'` placeholder — user will provide section data separately. |
| Fix year calculation | `ff283ed` | `current_year - batch_year + 1` was overcounting by 1. Correct formula: `current_year - batch_year`. |

### Enrollment Result
- **2495** photos scanned across all batches (2022 LE, 2022, 2023, 2024, 2025)
- **2493** newly enrolled
- **1** skipped (already existed)
- **1** no-face detected: `23WH1A04A8` (ECE) — needs a better photo to re-enroll
- **0** errors

### Pending from this phase
- Backfill `student_name` when CSV is available
- Backfill `section` in `classes` table when section mapping is provided (currently `'TBD'`)
- Re-enroll `23WH1A04A8` with a better photo

---

---

## Session 7 — Phase 3.1 + Phase 2b: Admin Role + API Endpoints
**Date:** 2026-04-04

### Phase 3.1 — Admin Role in JWT

| Step | Commit | What |
|---|---|---|
| DB migration | `d2ea7f5` | `is_admin BOOLEAN NOT NULL DEFAULT FALSE` added to `faculty` via Alembic. `schema.sql` updated. Verified on live DB. |
| Role logic | `83ec932` | `faculty_service.identify_faculty_by_face` returns `is_admin`. `auth_v2` sets `role="admin"` if `is_admin` else `"faculty"`. `require_admin` dependency added to `security.py` — raises 403 for non-admin tokens. |
| Session fix | `c37978c` | `session_v2` role checks were `!= "faculty"` — blocked admins. Fixed to `not in ("faculty", "admin")` on all 3 faculty-gated endpoints. |

**To promote a faculty to admin:**
```sql
UPDATE faculty SET is_admin = TRUE WHERE faculty_id = <id>;
```

### Phase 2b — Missing Core APIs

| Commit | Endpoints |
|---|---|
| `1f3cd9f` | `POST /api/v2/admin/enroll-student`, `POST /api/v2/admin/enroll-faculty`, `GET/POST/DELETE /api/v2/admin/assignments`, `GET/POST /api/v2/admin/subjects` |
| `233d474` | `GET /api/v2/attendance/percentage` — per-subject attended/total with `at_risk` flag (< 75%) |
| `cccb52f` | `GET /api/v2/sessions/history` — past ended sessions with attendance count |

### Bug Fixes During Testing

| Commit | Fix |
|---|---|
| `9f1132b` | Auth login now checks faculty before student — admin/faculty role takes priority over student match |
| `7d0f758` | Login redirect now handles `user_type="admin"` → `faculty_dashboard_v2.html`. Fixed fallback to `index_v2.html` |

### Local Testing Setup
- `API_BASE_URL` in `script.js` changed to `http://localhost:8000` for local dev
- Test admin created: student `24WH1A05T5` copied to `faculty` table with `is_admin=TRUE` (`faculty_id=2`)
- Subject "Data Structures" created (`subject_id=1`) for testing assignments

---

---

## Session 8 — Bug fix, Faculty Enrollment, Phase 3 + Phase 4.1/4.2
**Date:** 2026-04-05

### Bug Fix — `total_sessions` undercounting (`7c6ff63`)

The `UNIQUE (assign_id, session_date)` constraint on `active_sessions` allowed only one row per assignment per day. When a faculty ended a session and started a new one on the same day, the INSERT conflicted and the code fell into a reactivation path that never incremented `total_sessions`. Result: counter stayed at 1 no matter how many sessions were held.

**Fix:** Dropped the full unique constraint; added a partial unique index `WHERE is_active = TRUE` — prevents two concurrent active sessions but allows multiple ended sessions per day. Removed the reactivation path from `start_session()`; every call now inserts a new row and increments `total_sessions`.

### Faculty Enrollment CLI (`0a0c6e8`)

Built `Database/enroll_faculty.py` — scrapes any BVRIT faculty page (plain HTML, no JS needed), extracts name / designation / JNTU ID / photo, runs InsightFace buffalo_l, inserts into `faculty` table.

- Alembic migration `add_jntu_id_faculty`: added `jntu_id VARCHAR(50) UNIQUE` to `faculty` table
- Single tool handles all departments via `--url` and `--dept` args
- Skips already-enrolled faculty by `jntu_id`; writes `no_face_faculty.txt` report

**Enrollment result (2026-04-05):**
| Dept | Enrolled |
|------|---------|
| CSE | 49 |
| BSH | 32 |
| ECE | 26 |
| AIML | 13 |
| EEE | 16 |
| **Total** | **136** |

Note: First run enrolled BSH faculty under `department='ECE'` due to a multiline URL paste issue in the shell. Fixed with a direct SQL `UPDATE faculty SET department='BSH' WHERE department='ECE'` before re-running remaining departments.

### Helper Scripts (`92fbf16`)

- `run.sh` — starts backend (uvicorn :8000) + frontend (http.server :8080) in parallel; Ctrl+C stops both
- `Database/run_enroll_faculty.sh` — runs `enroll_faculty.py` for all 5 departments in sequence (avoids multiline URL paste issues)

### Phase 3.2 — HttpOnly Cookies (`20372ce`, `1cda9d2`)

| File | Change |
|------|--------|
| `config.py` | Added `COOKIE_SECURE` env var |
| `security.py` | `get_current_user` reads from `access_token` cookie; removed `OAuth2PasswordBearer` |
| `auth_v2.py` | Login sets HttpOnly cookie via `Set-Cookie`; token no longer in JSON response; added `POST /logout` to clear cookie |
| `api-v2.js` | Removed all `Authorization` headers + localStorage token reads; added `credentials: 'include'` to every fetch; added `logoutV2()` |
| `script.js` | `performAutoLogout` calls `logoutV2()`; timer check uses `user_type` instead of `access_token`; removed dead `getAccessToken()`/`getToken()` |
| `login_v2.html` | Removed `localStorage.setItem('access_token', ...)` |
| `faculty/student dashboards` | `handleLogout` calls `logoutV2()` instead of `localStorage.clear()` |

Production: set `COOKIE_SECURE=true` on Render (enables `SameSite=none; Secure` for cross-origin Netlify→Render).

### Phase 3.3 — Redis Rate Limiter (`c4ea7d3`)

Replaced in-memory dict with Redis `INCR`+`EXPIRE` fixed-window per IP. All Render instances share one Redis — counter can no longer be bypassed by routing requests across dynos. Falls back to in-memory automatically if `REDIS_URL` is unset (local dev works without Redis).

Production: set `REDIS_URL` on Render.

### Phase 4.1 + 4.2 — Startup Validation + Structured Logging (`85e3b85`)

**4.1:** `main.py` raises `RuntimeError` on boot if `DATABASE_URL` or `JWT_SECRET` are missing — fails immediately instead of crashing mid-request.

**4.2:** `app/core/logging_config.py` configures `pythonjsonlogger` — every log line is a JSON object. Request logging middleware added to `main.py` (method, path, status, duration_ms per request). Key events logged:
- `login_success` / `login_failed` in `auth_v2.py`
- `attendance_marked` / `attendance_duplicate` in `attendance_v2.py`
- `session_started` / `session_ended` in `session_v2.py`

---

## Phase Status

| Phase | Status |
|-------|--------|
| Phase 0 — Critical bug fixes | **Complete** |
| Phase 1 — Architecture cleanup (V1 deletion, ORM drop, name columns, HNSW fix) | **Complete** |
| Phase 2 — ArcFace migration (face-api.js → InsightFace buffalo_l, 128→512 dim) | **Complete (2026-04-01)** |
| Phase 2a — Student enrollment CLI | **Complete (2026-04-04)** — 2493 students enrolled |
| Phase 2b — Missing core APIs | **Complete (2026-04-04)** |
| Phase 3.1 — Admin role in JWT | **Complete (2026-04-04)** |
| Phase 3.2 — HttpOnly cookies | **Complete (2026-04-05)** |
| Phase 3.3 — Redis rate limiter | **Complete (2026-04-05)** |
| Phase 4.1 — Startup validation | **Complete (2026-04-05)** |
| Phase 4.2 — Structured JSON logging | **Complete (2026-04-05)** |
| Phase 4.3 — Threshold calibration | Pending — needs real login data |
| Phase 4.4 — pytest suite | Pending |
| Phase 4.5 — Locust load test | Pending |
| Faculty enrollment (BVRIT website scraper) | **Complete (2026-04-05)** — 136 faculty across 5 departments |
| Phase 5 — UX completions (names, attendance %, live count, manual override) | Not started |
