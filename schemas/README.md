# schemas/

JSON Schemas (draft 2020-12) for every contract in the repo. CI rejects files that do not validate. Human-owned.

| Schema | Validates |
|---|---|
| `detection.schema.json` | `detections/*/*/rule.yml` |
| `scenario.schema.json` | `lab/scenarios/**` |
| `validation-request.schema.json` | TD to DV requests (no test-data field by design) |
| `validation-report.schema.json` | `lab/reports/validation/**` |
| `hunting-payload.schema.json` | `queues/new-detections/**` |
| `tuning-item.schema.json` | Sanitised Jira items for the dashboard |

Check: `sentinel-lab validate --kind <kind> <path>`.
