# site/

Static GitHub Pages dashboard (vanilla HTML, CSS, JS; no build tooling, no CDN). Four tabs: Build and metrics, Tuning queue, New detections, Validation runs.

- `index.html`, `assets/`: the page.
- `data/build-progress.json`: hand-maintained pipeline and phase status.
- `data/sample/`: sample data shown when Jira is not configured.

Data is generated into `build/site/data/` by `scripts/build_site_data.py`. Security: `textContent` only, https links only, tenant names aliased (`docs/decisions/0005-pages-data-sanitization.md`). Preview: `python scripts/build_site_data.py && python -m http.server -d build/site`.
