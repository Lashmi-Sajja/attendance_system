---
name: Verify DB schema after every migration
description: After every Alembic migration, query the live DB to confirm column types and indexes — do not rely on Alembic exit code alone
type: feedback
---

After every database migration, immediately query the actual schema to verify the change took effect. Check column types and indexes on the live DB.

**Why:** `atttypmod` arithmetic for pgvector is not straightforward — the naive formula gave wrong results during Step 3. A live insert/reject test was required to confirm the column was actually vector(512).

**How to apply:** After `alembic upgrade head`, run a targeted query or insert test against the affected tables before committing.
