---
name: mitre-mapping
description: Map detections to ATT&CK tactics and the most specific techniques. Use when tagging or reviewing technique coverage.
---

# MITRE mapping

- Use the most specific sub-technique that fits (`T1110.003`, not `T1110`).
- Tactics use Sentinel names without spaces (`CredentialAccess`).
- One detection maps to the techniques its logic actually evidences, not adjacent ones.
- If unsure, list the candidate techniques in the PR instead of guessing; a reviewer decides.
- Do not invent technique IDs; verify against the current ATT&CK matrix.
