---
name: Resume state — Phase 2 gaps + Phase 3 plan
description: Exact state of the conversation when user paused; what was discussed and what to do next when resuming
type: project
---

## Where we left off (2026-04-01)

User asked to fill Phase 2 gaps and then proceed to Phase 3. A Plan agent was about to be launched to explore the codebase and produce a step-by-step implementation plan, but the user paused the session before it ran.

## What was discussed this session

1. User asked for a status report from CLAUDE.md + SESSION_LOG.md — delivered in full.
2. User added Rule 8 to CLAUDE.md: "Proactively flag issues, gaps, and better approaches — act as collaborator, not executor."
3. User said: "fill the gaps of phase 2 and proceed to phase 3."

## Phase 2 gaps still to implement

- **Schema:** add `student_name` column to `students` table, `faculty_name` to `faculty` table (Alembic migration required)
- **Schema:** HNSW vector indexes are missing from `migrate_to_prod_schema.py`
- **Enrollment API:** `POST /api/v2/admin/enroll-student` and `POST /api/v2/admin/enroll-faculty` — accept face image, extract InsightFace embedding, store in DB
- **Timetable CRUD:** `POST/GET/DELETE /api/v2/admin/assignments`
- **Attendance percentage endpoint:** attended / total_sessions per subject (for students)
- **Session history endpoint:** for faculty

## Phase 3 — Security Hardening (to follow after Phase 2 gaps)

- Replace `localStorage` JWT storage with HttpOnly cookies + `POST /api/v2/auth/logout` endpoint
- Replace in-memory rate limiter with Redis-backed limiter
- Add admin role to JWT; guard enrollment/timetable endpoints with admin-only dependency

## How to resume

When user returns, say: "Ready to resume — shall I start with the Phase 2 schema migration (student_name/faculty_name + HNSW indexes), then build the enrollment API, timetable CRUD, and the two missing query endpoints, before moving into Phase 3?"

Then launch the Plan agent to explore the codebase before writing any code.
