---
name: Grep before marking deletion complete
description: Before declaring any code deletion done, grep the entire codebase for imports, __init__.py re-exports, and string references to the deleted symbol
type: feedback
---

Before marking any deletion complete, grep the entire codebase for every import, `__init__.py` re-export, and string reference to the deleted symbol. Do not commit until the grep is clean.

**Why:** Over-replacement bug during Step 4 (SIMILARITY_THRESHOLD rename) showed that blind find-and-replace can corrupt names. Similarly, Phase 1 V1 deletion required multiple follow-up commits to clear stray imports.

**How to apply:** After any delete or rename, run `grep -r "<old_name>" .` across the whole repo before committing.
