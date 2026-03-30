# Codebase Audit — Facial Recognition Attendance System
**Auditor:** Senior Engineer (Claude)
**Date:** 2026-03-30
**Branch:** `newsample`
**Scope:** Full codebase review — architecture, security, correctness, completeness

---

## 1. What's Been Built

### System Purpose
A session-based attendance system for an academic institution. Faculty start a session (per subject/class), and students mark attendance by scanning the faculty member's face — proving physical co-location rather than just claiming presence.

### Core Stack
- **Backend:** FastAPI + SQLAlchemy + PostgreSQL + pgvector (HNSW indexes)
- **Frontend:** Vanilla JS + face-api.js (TensorFlow.js), served statically (Netlify)
- **Auth:** Passwordless, JWT (HS256), facial recognition only
- **Deployment:** Backend on Render, Frontend on Netlify, DB on cloud PostgreSQL

### What Actually Works
- V2 schema is well-designed (7 tables: classes, students, faculty, subjects, faculty_assignments, active_sessions, attendance)
- V2 API endpoints exist for login, session management, and attendance marking
- Facial recognition is done client-side (128-dim embeddings via face-api.js), only the embedding vector hits the backend
- Connection pooling is configured (20 base + 40 overflow)
- Rate limiting exists on login (10/min) and attendance (20/min) endpoints
- Auto-logout timer (35 min client-side, 30 min JWT expiry)
- HNSW vector indexes defined in schema.sql for fast similarity search
- Data migration scripts and synthetic data generator are ready

---

## 2. What's Incomplete or Broken

### 2.1 Critical Bugs

#### Bug: CORS wildcard + credentials — invalid and insecure
**File:** `Prototype/backend/app/main.py:26`
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # ← wildcard
    allow_credentials=True, # ← credentials=True with wildcard is both invalid per spec and a security hole
    ...
)
```
The specific origins list on lines 13–22 is defined but **never used**. Browsers will reject credentialed requests with a wildcard origin. Fix: pass the `origins` set, not `["*"]`.

#### Bug: Student-class mismatch not validated when marking attendance
**File:** `Prototype/backend/app/api/endpoints/attendance_v2.py:21`
The mark-attendance endpoint checks that the faculty face matches the session's faculty, but it does **not** verify that the student's `class_id` (from their JWT) matches the session's `class_id`. A student from class A can mark attendance in class B's active session if they scan the correct faculty face. This defeats the core trust model of the system.

#### Bug: `total_sessions` double-increments on session restart
**File:** `Prototype/backend/app/services/session_service_new.py:44`
When a session is reactivated (ended and restarted within the same day), `total_sessions` is incremented again. This counter will drift from reality over time.

#### Bug: TOCTOU race condition in session start
**File:** `Prototype/backend/app/services/session_service_new.py:13`
The check-then-insert for session creation is not atomic. Two concurrent faculty requests for the same assignment could both pass the `SELECT` check and race to `INSERT`, causing a constraint violation that bubbles up as an unhandled DB exception rather than the intended `ValueError`. Fix: use `INSERT ... ON CONFLICT` or `SELECT FOR UPDATE`.

#### Bug: TOCTOU in attendance marking
**File:** `Prototype/backend/app/services/attendance_service_new.py:14`
Same pattern: manual check then insert. The DB `UNIQUE (roll_no, session_id)` constraint will catch the duplicate, but the error will be a raw `IntegrityError`, not the intended `ValueError("Attendance already marked...")`. The endpoint catches only `ValueError`, so the IntegrityError will propagate as an unhandled 500.

#### Bug: Auto-logout redirects to V1 login
**File:** `Prototype/backend/../frontend/static/script.js:53`
```javascript
window.location.href = 'login.html'; // ← V1 page
```
V2 users navigating V2 pages will be redirected to the V1 login flow after timeout.

---

### 2.2 Security Issues

#### No enrollment endpoint in V2
There is no V2 API route to enroll a new student or faculty member. The only enrollment endpoint (`POST /api/admin/enroll-user`) is in `admin.py` and writes to the **old V1 `users` table**. This means the V2 system cannot be populated through the API — only through direct DB scripts or the synthetic data generator.

#### JWT stored in `localStorage`
**File:** `Prototype/backend/../frontend/static/script.js:49`
`localStorage` is readable by any JavaScript on the page, making the token vulnerable to XSS. HttpOnly cookies are the correct approach for token storage.

#### Rate limiter not distributed
**File:** `Prototype/backend/app/middleware/rate_limiter.py`
The rate limiter is in-memory and process-local. If the backend runs with multiple Uvicorn workers (or horizontally scales), each worker has an independent counter. An attacker can make `N * max_requests` requests in a minute. Even single-process, memory is never bounded — the `defaultdict` grows forever if not cleaned up (cleanup only runs on each new request).

#### No input validation on `assign_id` ownership
**File:** `Prototype/backend/app/api/endpoints/session_v2.py:36`
When faculty starts a session via `POST /api/v2/sessions/start`, the `assign_id` is accepted without verifying it belongs to the authenticated faculty member. Any authenticated faculty can start a session for any assignment.

#### JWT token expiry mismatch
`ACCESS_TOKEN_EXPIRE_MINUTES = 30` (server) vs `AUTO_LOGOUT_TIME = 35 * 60 * 1000` (client). A user warned at 30 min already has an expired token; any request during the 30–35 min window will fail with 401.

---

### 2.3 Incompleteness

#### Missing name fields on `students` and `faculty`
The DB schema has no `name` column for either table. You cannot display "Welcome, Priya" or show which faculty is teaching a class. The faculty dashboard shows `faculty_id` (an integer) with no human-readable identity. The `faculty_info` returned on login is only `{"department": "CSE"}`.

#### No timetable management
There is no API or UI for managing faculty assignments (the timetable). The `faculty_assignments` table must be populated manually or by script. No CRUD endpoints exist.

#### No attendance percentage/report
The student attendance view shows raw records but does not calculate or display attendance percentage per subject — the primary metric students and faculty care about.

#### V1 dead code throughout
The entire V1 layer is still active: `auth.py`, `session.py`, `attendance.py`, `admin.py`, `user.py`, `session.py` (model), `attendance.py` (model), `user_service.py`, `session_service.py`, `attendance_service.py`, `profile.py`. All V1 frontend pages also exist. This is ~40% of the codebase that serves no production purpose.

#### SQLAlchemy ORM models defined but never used
All the V2 SQLAlchemy model files (`student.py`, `faculty.py`, `class_model.py`, etc.) are defined but never used by any service. All V2 queries use raw `text()` SQL. The models are orphaned code.

#### HNSW indexes missing from Alembic migrations
The `schema.sql` defines HNSW indexes for vector columns but the Alembic migration `migrate_to_prod_schema.py` does not include them. Running `alembic upgrade head` will produce a schema without the performance-critical vector indexes.

#### V2 frontend pages not fully wired
`api-v2.js` exists but the V2 HTML pages need to be individually verified — it is unclear whether all V2 pages import and use the correct V2 API functions vs. calling old V1 functions from `script.js`.

#### No error handling for face-api.js model loading failure
`loadFaceApiModels()` returns `false` on failure but callers do not appear to consistently check the return value before attempting face detection.

---

## 3. Architectural Decisions: Agree / Disagree

### Agree

**Client-side facial recognition** — Running face-api.js in the browser and sending only the 128-dim embedding to the backend is correct. It preserves privacy, reduces server load, and avoids storing raw biometric images. This is the right call.

**Session-based attendance model** — Faculty starting a session and students scanning the faculty face is a sound design that prevents ghost attendance and proxy attendance simultaneously. The trust model is solid.

**Separate `students` and `faculty` tables** — These entities have genuinely different relationships and auth roles. A unified `users` table would complicate queries and role management.

**pgvector with HNSW** — Correct choice for approximate nearest neighbor search on embeddings at scale. The 128-dim vectors and `<=>` (cosine distance) operator are appropriate for face-api.js embeddings.

**FastAPI + PostgreSQL** — Good foundation. FastAPI's async support, automatic OpenAPI docs, and dependency injection are well-used. PostgreSQL is the right database for this workload.

**`faculty_assignments` as the timetable pivot** — The `(faculty_id, subject_id, class_id)` unique constraint correctly models a timetable. Linking `active_sessions` to `assign_id` rather than raw faculty/class IDs is architecturally clean.

---

### Disagree

**Parallel V1/V2 coexistence** — This is the biggest architectural problem. Having two complete parallel systems (schemas, models, services, endpoints, frontend pages) with no plan to retire V1 creates massive confusion, doubles maintenance burden, and leaves dead security surface area. V1 should have been removed when V2 was introduced, not kept alongside it.

**Raw SQL everywhere in V2 services** — Services bypass SQLAlchemy ORM and write raw `text()` queries. This means the ORM models are dead weight, there's no type safety on query results, and refactoring the schema requires hunting down SQL strings scattered across files. Either use the ORM properly (with relationships and type-safe queries) or drop SQLAlchemy and use psycopg2 directly. The current hybrid is the worst of both worlds.

**CORS wildcard with credentials** — Already noted as a bug. Beyond being broken, the design intent (hardcoded origins list that isn't actually used) suggests this was configured carelessly.

**In-memory rate limiter as a singleton** — Acknowledged in comments as "use Redis in production" but shipped as-is. In-memory rate limiting on a deployed Render backend with restarts or multiple workers is meaningless. This should have been a Redis/database-backed limiter from the start or omitted with a TODO.

**`localStorage` for JWT** — XSS-vulnerable token storage is a common mistake but a significant one for a system that handles institutional attendance data. HttpOnly cookies with SameSite=Strict would be trivially better.

**No faculty/student names in schema** — The schema optimizes for storage compactness but creates a system where nobody can be identified by name. This will require a schema migration as soon as any real UI is needed.

**`total_sessions` counter denormalized into `faculty_assignments`** — This counter can be derived from `COUNT(*) in active_sessions WHERE assign_id = X`. Denormalizing it creates drift bugs (already present) and synchronization complexity. It should be removed and computed on query.

**Auto-logout is client-side only** — Client-side logout is a UX feature, not a security control. The JWT server expiry (30 min) is the real security. The 35-min client timer provides a false sense of additional security. Worse, the mismatch means expired tokens are still being used client-side during the 30–35 min gap.

---

## 4. Recommended Plan to Complete This

### Phase 0: Stop the Bleeding (1–2 days)
Before building anything new, fix the critical bugs and security issues.

1. **Fix CORS** — Pass the `origins` set to `allow_origins`, remove `["*"]`.
2. **Fix student-class validation** — In `mark_attendance`, extract `class_id` from the JWT and verify it matches `session → assign → class_id`.
3. **Fix `assign_id` ownership check** — In `start_session`, verify the `assign_id` belongs to the authenticated faculty's `faculty_id`.
4. **Fix race conditions** — Replace check-then-insert with `INSERT ... ON CONFLICT DO NOTHING RETURNING ...` in both session start and attendance marking.
5. **Fix `total_sessions`** — Remove the counter entirely; derive it from a COUNT query. Or at minimum, don't increment on session reactivation.
6. **Fix auto-logout redirect** — Point to `login_v2.html` (or a unified login page).
7. **Fix JWT/auto-logout timing** — Make client timer (25 min warning, 30 min logout) match server expiry (30 min).

### Phase 1: Clean Up the Architecture (3–5 days)
1. **Delete V1** — Remove all V1 endpoints, models, services, and frontend pages. Keep only V2. This reduces the codebase by ~40% and eliminates confusion.
2. **Add names to schema** — Add `student_name VARCHAR(100)` to `students` and `faculty_name VARCHAR(100)` to `faculty`. Write the Alembic migration.
3. **Add HNSW indexes to Alembic** — Ensure `alembic upgrade head` produces the same schema as `schema.sql`, including vector indexes.
4. **Drop the ORM models or use them** — Decision point: either rewrite services to use SQLAlchemy ORM (relationships, typed queries) or delete the model files and use raw SQL with psycopg2. I recommend using the ORM — write `relationship()` declarations and use them in services.
5. **Remove `total_sessions` from `faculty_assignments`** — Replace with a view or computed query.

### Phase 2: Missing Core Features (1 week)
1. **Enrollment API (V2)** — `POST /api/v2/admin/enroll-student` and `POST /api/v2/admin/enroll-faculty`. Requires auth (admin role or separate admin key). This is the prerequisite for any real deployment.
2. **Timetable CRUD** — `POST/GET/DELETE /api/v2/admin/assignments` for managing faculty assignments. Without this, the system is unmanageable.
3. **Attendance percentage endpoint** — For a given student and subject, return `attended / total_sessions * 100`. This is the most important metric in the system.
4. **Session history endpoint** — Faculty should be able to view past sessions, not just the current active one.

### Phase 3: Security Hardening (3–4 days)
1. **Switch to HttpOnly cookies** — Replace `localStorage` token storage with a `Set-Cookie: httpOnly; SameSite=Strict; Secure` flow. Requires a `/api/v2/auth/logout` endpoint that clears the cookie.
2. **Replace in-memory rate limiter** — Use Redis (recommended) or a DB-backed limiter. If Redis is not available, use `slowapi` with a Redis backend on Render.
3. **Add an admin role** — The enrollment and timetable endpoints need an admin guard. Add `role: "admin"` to the JWT claim and a corresponding check.
4. **Validate embedding dimensions server-side** — Already done for login (128-dim check). Add the same check to the attendance endpoint's `faculty_face_embedding`.

### Phase 4: Production Readiness (1 week)
1. **End-to-end testing** — Write pytest tests for all V2 endpoints. Minimum: login flow, session start/end, attendance mark, duplicate detection, class mismatch rejection.
2. **Load testing** — Use Locust to simulate 500 concurrent students marking attendance. Identify bottleneck (likely the vector similarity query under load).
3. **Logging and observability** — Add structured logging (JSON) to all endpoints. Log: user_id, role, action, session_id, latency, errors. Render has log streaming.
4. **Environment config audit** — Ensure `JWT_SECRET` is a strong random value in production, not a default. Add startup validation that fails loudly if critical env vars are missing.
5. **Unified login page** — Merge `login.html` and `login_v2.html` into a single page. Remove the V1 entry point entirely.

### Phase 5: UX Completions (3–4 days)
1. **Faculty name display** — Show faculty name on dashboards and session cards (requires Phase 1 schema change).
2. **Attendance percentage display** — Student dashboard shows per-subject attendance % and whether they are at risk (< 75%).
3. **Session attendance count live update** — Faculty dashboard shows real-time count of how many students have marked attendance in the active session.
4. **Manual attendance override (admin)** — Faculty can manually mark a student present after the session ends (e.g., for technical failures).

---

## Priority Stack Rank

| Priority | Task | Effort | Risk if Skipped |
|----------|------|--------|-----------------|
| P0 | Fix CORS wildcard + credentials | 30 min | Security hole |
| P0 | Fix student-class validation | 2 hrs | Core trust model broken |
| P0 | Fix assign_id ownership check | 1 hr | Any faculty can hijack any session |
| P0 | Fix race conditions (session + attendance) | 2 hrs | 500 errors in production |
| P1 | Delete V1 layer | 1 day | Ongoing confusion, security surface |
| P1 | Add names to schema | 2 hrs | System unusable for real users |
| P1 | Fix HNSW in Alembic migrations | 1 hr | Slow queries in production |
| P1 | Enrollment API (V2) | 1 day | Cannot onboard users |
| P2 | Timetable CRUD API | 2 days | Manual DB operations required |
| P2 | Attendance percentage endpoint | 1 day | Core metric missing |
| P2 | Replace rate limiter | 1 day | Ineffective in production |
| P3 | HttpOnly cookies for JWT | 1 day | XSS token theft risk |
| P3 | End-to-end tests | 3 days | No regression safety |
| P3 | Load testing | 1 day | Unknown production capacity |

---

## Summary

The project has a sound conceptual design and a working foundation. The V2 schema, the session-attendance flow, the client-side facial recognition approach, and the tech stack choices are all correct. The work done on connection pooling and HNSW indexes shows production thinking.

However, the codebase is at a prototype stage with real gaps before it can be trusted with actual attendance data:

- **Three critical logic bugs** (class mismatch, assign_id ownership, race conditions) undermine the core attendance integrity
- **One critical security misconfiguration** (CORS) breaks production use
- **The parallel V1/V2 architecture** is the biggest ongoing liability and must be resolved by deleting V1
- **Missing names in schema** and **no enrollment API** mean the system cannot be meaningfully used with real people

The estimated effort to reach a deployable, trustworthy state is approximately 3 weeks of focused engineering work.
