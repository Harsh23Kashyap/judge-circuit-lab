# Public delivery boundary

Published repository: Harsh23Kashyap/judge-circuit-lab. Pages: https://harsh23kashyap.github.io/judge-circuit-lab/. The explicit public boundary was reviewed before publication; delivery and CI evidence are in DELIVERY.md.

Publish only this project's own implementation, bounded source metadata, numerical derived data, saved results, study documentation, licences, static application and delivery workflow:

- Root Markdown, licence files, requirements, freeze hashes, build script and .gitignore
- `src/*.py`, `scripts/acquire.py`, `scripts/range_probe.py`, `tests/*.py`
- `derived/frozen-ids.json`, `derived/paired-rows.json`, `derived/acquisition-report.json`
- `sources/parquet-index.json`, `sources/projection-ledger.json`, `sources/acquisition-attempts.json`
- `results/*.json`, `results/run.log`, `results/selection-freeze.sha256`
- `website/{template.html,style.css,app.js,data.js,index.html,editor.html,UI-REVIEW.md}` and local OFL font files/licences/source notes
- `.github/workflows/pages.yml`

Exclude: original paper PDF/extracted text, full upstream source clone, feasibility first-row responses, local projected Parquet/range caches, acquisition lock, virtual environment, Python caches, browser development/axe harness, screenshots, generated deployment directory and all private portfolio/tracker/outreach/resume/contact/correspondence files outside this project. No API token, authentication record, personal-mail record or raw question/justification text belongs in the publication.

The workflow builds an allowlisted `website/dist` containing only index/app/data, exact summary JSON, fonts and `.nojekyll`. It never uploads the whole project directory as a site.
