---
name: lab-operations
description: Run the sentinel-lab CLI safely against the sandbox. DV agent only.
---

# Lab operations (DV)

Playbook: `docs/playbooks/dv-run-validation.md`.

```
sentinel-lab validate --kind scenario lab/scenarios/generated/
sentinel-lab validate-detection <detection.yaml> --dry-run
sentinel-lab validate-detection <detection.yaml>
```

Exit codes: 0 pass, 1 error, 2 fail, 3 inconclusive, 4 safety refusal. On 4, stop and escalate; never change the allowlist. Never ingest outside the sandbox.
