# lab/tables/

One JSON file per sandbox table: logical name (what detections query), sandbox name (`*_CL`), and columns. Bicep (`infra/modules/ingestion.bicep`) and the generator read these same files, so the deployed schema and generated events cannot drift. Adding a table: `docs/lab/environment-iac.md`.
