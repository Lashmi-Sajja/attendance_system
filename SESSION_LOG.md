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

## Session 3 — Phase 2: ArcFace Migration (IN PROGRESS)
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

### Approved Migration Plan (12 steps)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Add `insightface`, `onnxruntime`, `opencv-python-headless`, `python-multipart` to `requirements.txt` | **requirements.txt updated — install blocked (no network in this environment)** |
| 2 | Create `app/services/face_service.py` — InsightFace singleton + `extract_embedding(image_bytes)` | Not started |
| 3 | Alembic migration: `vector(128)` → `vector(512)` + rebuild HNSW indexes; update `schema.sql` | Not started |
| 4 | Update `SIMILARITY_THRESHOLD` → `ARCFACE_SIMILARITY_THRESHOLD = 0.50` in both services (marked for calibration after real enrollment testing) | Not started |
| 5 | Update `auth_v2.py`: accept `UploadFile` image instead of `List[float]` embedding | Not started |
| 6 | Update `attendance_v2.py`: accept `UploadFile` image + `Form` session_id instead of JSON embedding | Not started |
| 7 | Update `script.js`: remove `loadFaceApiModels()` + `getFaceEmbedding()`; add `captureFrameAsBlob()` | Not started |
| 8 | Update `api-v2.js`: `loginWithFaceV2` and `markAttendanceV2` send `FormData` instead of JSON | Not started |
| 9 | Update `login_v2.html` and `mark_attendance_v2.html`: remove face-api.min.js; use `captureFrameAsBlob()` | Not started |
| 10 | Update ORM models: `Vector(128)` → `Vector(512)` in `models/student.py` and `models/faculty.py` | Not started |
| 11 | Update `populate_students.py`: replace `face_recognition` with InsightFace buffalo_l | Not started |
| 12 | Update CLAUDE.md | Not started |

### Blocker

`pip install insightface` failed — DNS resolution failure in this environment (no outbound network). The packages must be installed manually before Steps 2–12 can proceed. Once network access is available, run:

```bash
cd Prototype/backend
source venv/bin/activate
pip install insightface onnxruntime opencv-python-headless python-multipart
```

### Files Changed This Session

| File | Change |
|------|--------|
| `Prototype/backend/requirements.txt` | Added `python-multipart`, `insightface`, `onnxruntime`, `opencv-python-headless` |

---

## Phase Status

| Phase | Status |
|-------|--------|
| Phase 0 — Critical bug fixes | **Complete** |
| Phase 1 — Delete V1 code | **Complete** |
| Phase 2 — ArcFace migration (face-api.js → InsightFace buffalo_l, 128→512 dim) | **In progress — blocked on network for pip install** |
| Phase 3 — Security hardening (HttpOnly cookies, Redis rate limiter, admin role) | Not started |
| Phase 4 — Production readiness (tests, load testing, logging) | Not started |
| Phase 5 — UX completions | Not started |
