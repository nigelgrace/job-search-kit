# Prepare once (per request)

Used by `job-search` (career record and scripts only: skip the template and maps), `cv-formatter` and `cover-letter-generator`.

1. Make a fresh work folder. Download `CV History` as plain text (see `drive-workspace.md`) and save it as `cv_history.txt`. For a document (not a search), also download from the Drive workspace **once**: `CV Template.docx` as `cv_template.docx`, `CV Template Map.json` as `cv_map.json`, `Cover Letter Template.docx` as `letter_template.docx`, `Cover Letter Template Map.json` as `letter_map.json`.
2. Copy the plugin's `scripts/` folder next to it and run:
   `python3 -I scripts/parse_cv_history.py cv_history.txt WORK --cutoff-years [Earlier career cut-off]`
   **If `python3` isn't found** (common on Windows), use `py` or `python` with the same options, for every script in this request.
3. **If the summary shows `current_markers: 0`, stop**: follow "Current CV markers missing" in `cv-history-format.md` before doing anything else.
4. Read `WORK/cv_digest.txt`. This is the only copy of CV History you need to read. Refer to bullets by ID (`r1b3`, and `r1b3a1` for an older wording of it).

If `python-docx` is missing: `pip install python-docx --break-system-packages`.

