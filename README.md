# Reading Safe
### A Kobo-inspired reading continuity & QA companion — Asma Ahmed

**Independent portfolio concept, not an official Rakuten Kobo product.**

## Why this exists
Kobo's public support article (updated Oct 28, 2026) describes reports of missing sideloaded content, highlights, notes and reading statistics after certain firmware updates. It also describes released fixes and advises against rolling back, resetting or signing out. This prototype does not claim that every customer is affected or that the issue remains unresolved. Instead it demonstrates a proactive, read-only pre/post update verification workflow.

- [Official Kobo support: missing books, reading stats or notes after software update](https://help.kobo.com/hc/en-us/articles/43753873356055-Missing-books-reading-stats-or-notes-after-Kobo-software-update)
- [Customer discussion: update and lost reading stats](https://www.reddit.com/r/kobo/comments/1wjd206/new_kobo_update/)
- [Community reference: database schema](https://readwyn.com/blog/kobo-folder-and-koboreader-sqlite/)
- [Community reference: books and annotations](https://gist.github.com/ozgurkalan/730f76e2ca7df552151c09a1df8d36bd)

## Quick start (no dependencies)
1. Extract the ZIP.
2. For an instant demo, open `web/index.html` in a modern browser. Demo data is already loaded. JSON snapshots work directly in this mode.
3. For real SQLite import, install Python 3.10+ if needed. In a terminal inside this folder run `python server.py` (Windows: `py server.py` also works).
4. Open http://127.0.0.1:8765. Stop the local server with Ctrl+C.

## 90-second interview demo
1. Overview: explain the problem and the distinction between the synthetic demo and real imports.
2. Compare snapshots: five findings appear: one missing book, reduced reading progress and time, and two missing annotations.
3. Select High severity to focus on the potentially most impactful findings. Click **View saved text** on a missing annotation.
4. Export the before snapshot and notes; export the comparison report for QA/support handoff.
5. Open My library and switch between before and after. Show search and filters.
6. Explain how the app never writes to the device; real import reads a copied SQLite database and requires the local server. The demo does not imply a real device defect.

## Real snapshot workflow
- Copy `.kobo/KoboReader.sqlite` from your own eReader to a local folder while connected over USB. Do not edit the original. A raw copy may omit pending write-ahead log changes; this prototype does not import WAL sidecars. Safely eject following Kobo guidance.
- Run the local server and choose the copy with **Import snapshot** (before). Export the JSON immediately to a safe location. Before/after labels describe the comparison slot; verify that the original copies represent the intended time points. `capturedAt` for SQLite imports is extraction time, not device capture time.
- After an update, import a new copy as the after snapshot. If reopening the app, import the previously exported JSON as before. Use the same device/library for both snapshots.
- Alternatively, convert a SQLite copy to JSON offline: `python server.py --extract path/to/copied.sqlite --output snapshot.json`.
- Test the real import route with synthetic databases in `samples/` (no Kobo device required). These are fixtures, not actual device backups.

## Architecture
- HTML/CSS/JavaScript: responsive, accessible-first, no external fonts/assets or framework dependency.
- `web/core.js`: schema validation, deterministic sample data and comparison engine.
- `server.py`: Python standard library HTTP server, bound to loopback, temporary upload, SQLite read-only immutable query connection; no device writes and no external service.
- Comparison uses stable content IDs and bookmark IDs. Negative changes are reported, not automatically corrected. Missing/changed notes are compared only when both annotation tables are available.
- Browser session in memory only; nothing is automatically persisted. Export JSON to preserve a reference. Report excludes note text by design; full snapshots and note exports contain sensitive reading data.

## Limits / next steps
- No actual eReader tested; compatibility with all firmware versions is not established. Synthetic fixtures exercise a community-documented subset of the database schema.
- Content records are not ebook files; this is not a full device backup or restore tool. No cloud sync, firmware operations, DRM access, direct device modification, My Words, stylus marks or complete reading analytics.
- Missing catalog records can mean intentional deletion, library changes or an ID migration. Reading time/progress can change intentionally. Unknown fields cannot be assessed. All findings require verification.
- Database uploads limited to 64 MB. Only use trusted copies. Uncheckpointed WAL data is excluded. For real deployments, implement consistent SQLite backup acquisition, firmware/schema compatibility tests, and stronger data handling and resource constraints.
- In a production Kobo integration: add consent-driven pre-update capture, stable book identity mapping, signed firmware test fixtures, device regression matrix, customer-friendly migration verification and official support escalation. Do not claim those features are implemented.

## Run tests
From the root: `python -m unittest discover -s tests -v` and `node --test tests/core.test.js` (Node 18+). No third-party packages required for unit tests.

## Success metrics to evaluate (proposed, not measured)
- Detection recall on labeled update regression fixtures; false positive rate on intentional library changes.
- Percentage of supported annotations captured and exportable; time to detect a change; median time to prepare a support report.
- Device model / firmware schema coverage; customer task completion and accessibility testing.

## Verification performed
- 10 JavaScript comparison/validation tests and 5 Python extraction tests passed.
- Chromium smoke checks passed for the UI rendered with inline local assets: navigation, severity filter, saved text dialog, report download, library search, JSON import and mobile width. Direct browser navigation and loopback HTTP connections were blocked/unavailable in the test environment. Both synthetic SQLite database extraction checks passed directly through the same parser; the HTTP upload route was not verified end-to-end.
