# Building tailored CVs and cover letters

Documents are made **only when the user asks**, one job at a time (job searches never make them). Claude decides the wording; a script lays it out in the user's template and checks it. One build, one round of fixes if the script reports issues, and stop. Never rebuild to polish.

## Prepare once (per request)

1. Make a fresh work folder. Save the text of the `CV History` doc as `cv_history.txt`. For a document (not a search), also download from the Drive workspace **once**: `CV Template.docx` as `cv_template.docx`, `CV Template Map.json` as `cv_map.json`, `Cover Letter Template.docx` as `letter_template.docx`, `Cover Letter Template Map.json` as `letter_map.json`.
2. Copy the plugin's `scripts/` folder next to it and run:
   `python3 -I scripts/parse_cv_history.py cv_history.txt WORK --cutoff-years [Earlier career cut-off]`
3. **If the summary shows `current_markers: 0`, stop**: follow "Current CV markers missing" in `cv-history-format.md` before doing anything else.
4. Read `WORK/cv_digest.txt`. This is the only copy of CV History you need to read. Refer to bullets by ID (`r1b3`, and `r1b3a1` for an older wording of it).

If `python-docx` is missing: `pip install python-docx --break-system-packages`.

## The default: the full current CV, tweaked (`"mode": "full"`)

Unless the user's request says otherwise, a tailored CV is the user's **whole current CV** with its wording tweaked for this job. The script lays out every entry marked as on the current CV itself, in the current CV's order and presentation (roles shown in full, or as one line). Claude only supplies changes.

What Claude may change:
- **Profile**: reword it around the job, using only facts on the current CV. No new numbers.
- **Bullets** (`rewordings`): reword any bullet to fit the role, using its own `also` wordings or the advert's language, as long as it states **the same fact**. Numbers must come from that bullet's own wordings. Keep each about as long as the original (no more than about 15% longer), so the CV keeps its length. Most bullets can stay as they are.
- **Order** (`moves`): up to **two** bullets per role may move to the top of that role, when they're the most relevant to the advert. Everything else keeps the current CV's order. If the job came from a search and its log row has a **suggested bullet order** (column U), start from that, so the CV matches what the email told the user, unless the user asked for something else or the suggested bullet IDs no longer match their wording in the digest (CV History has changed since: then decide afresh and say so).
- **Skills** (`skills_order`): reorder the current CV's skills to put the most relevant first. None are added or removed.
- **Acronyms in both forms**: for a key term with a well-known acronym (FP&A, KPI, IFRS, ERP, CRM, P&L, M&A, SQL, HR, GDPR, BI and similar) that the record supports in either form, show both forms at the **first mention only**: "financial planning and analysis (FP&A)". Never expand company-specific or ambiguous abbreviations.
- Use the user's `Spelling` choice.

What Claude never does:
- Drop, add or trim content. Nothing on the current CV is left out, and nothing from older CVs is added.
- Add any skill, tool, system, sector, qualification, number or level of responsibility that the record doesn't show (`truthfulness.md`).

**Older content** (bullets, skills, roles or qualifications that are in CV History but not on the current CV): don't use it. If some of it would clearly strengthen this application, list it in the reply under **Worth considering** (one line each, with its ID). If the user then says "add that one", rebuild with it in `include`.

**ATS key terms**: list the advert's 10 to 15 key terms (`scoring.md`, Stage 3, step 4) in `ats_terms`. Make sure each term that's on the current CV is still visible after rewording.

### When the user asks for something different
"Make it 2 pages", "leave out the older roles", "a shorter version", "just the last 10 years": use **select mode** (`"mode": "select"`, the v0.4 method). Choose bullets by ID with priorities, and the script trims to `CV target pages` and `CV maximum pages`. In select mode:
- **Roles**: every role that isn't earlier career, newest first. Roles past the earlier-career cut-off become one line each.
- **Bullet budget**: recency counts more than relevance (about 5 to 7 for the latest role, 4 to 5 for the next, then 3 to 4, then 2 to 3; at least 2 each).
- **Priority** `p`: 1 = evidence for an essential requirement, 2 = normal, 3 = nice to have (dropped first). A bullet that's the only carrier of an ATS key term is never 3.
- **Profile** plus a shorter `profile_short`. **Skills**: 8 to 12 from the record. **`allow_max_pages`**: true only if several priority 1 and 2 bullets would otherwise be lost.

Unless the user says otherwise, select mode still uses only current-CV content.

## Cover letters

Follow `skills/cover-letter-generator/references/voice-and-structure.md`. Facts come **only from the current CV**: its current bullets and their `also` wordings, the profile, skills and qualifications. Older content isn't used, but may go under "Worth considering". Body = paragraphs and two bullet groups (three, then two). Date in the user's style ("29 November 2026" for UK spelling, "November 29, 2026" for US).

## jobs.json (one job per request)

```json
{"jobs": [{"id": "job",
  "cv": {"mode": "full",
         "filename": "Full Name CV - Job Title - Company",
         "profile": "Reworded profile.",
         "skills_order": ["Power BI", "FP&A", "Budgeting"],
         "rewordings": {"r1b2": "Same fact, reworded for this role."},
         "moves": {"r1": ["r1b4", "r1b3"]},
         "include": []},
  "ats_terms": [{"term": "FP&A", "forms": ["financial planning and analysis"], "essential": true},
                {"term": "Power BI"}, {"term": "budgeting", "forms": ["budget"]}],
  "letter": {"filename": "Full Name Cover Letter - Job Title - Company",
             "date": "29 November 2026",
             "recipient": ["Hiring Manager", "Company Ltd", "Town"],
             "greeting": "Dear Hiring Manager,",
             "body": ["Opening paragraph.", "Lead-in sentence.", {"bullets": ["...", "...", "..."]},
                      "Lead-in sentence.", {"bullets": ["...", "..."]}, "Leadership paragraph.", "Closing paragraph."],
             "closing": "Yours sincerely,"}}]}
```

Leave out `cv` or `letter` when only one was asked for. File names: `[Full Name] CV - [Job Title] - [Company]` and `[Full Name] Cover Letter - [Job Title] - [Company]`. For an agency listing use the agency's name.

## Build

```
python3 -I scripts/make_documents.py --workdir WORK --jobs WORK/jobs.json \
    --target-pages [CV target pages] --max-pages [CV maximum pages] [--pdf]
```

Add `--pdf` only if `Create PDF copies` is Yes. In full mode the script never trims; it compares the page count with the current CV's (from the `Current CV:` line in CV History, for example "2 pages", or `current_pages` in the job).

## Read the summary and fix once

- `"all_clear": true`: done. Don't inspect anything further.
- **Issues** are specific. Fix the content in jobs.json and rebuild once. If an issue remains after that, deliver the document and tell the user what to check.
  - `number_not_in_this_bullet`, `number_not_on_current_cv`, `number_not_in_cv_history`, `skill_not_in_cv_history`: a truthfulness failure. Remove or correct it. Never add to `allowed_numbers` unless the number is genuinely not about the user (such as a job reference).
  - `older_content_used`: remove it, unless the user asked for it (then add it to `include`).
  - `too_many_moves`: keep the two most relevant.
  - `longer_than_current_cv`: shorten the longest rewordings and the profile (the `notes` list names any rewording more than 15% longer than its original).
  - `ats_term_dropped_by_rewording`: a key term on the current CV disappeared in a rewording; put it back.
  - `over_page_limit`, `ats_term_in_record_not_on_cv` (select mode): choose fewer bullets, or swap in the bullet that carries the term.
  - Letter checks (`em_dash`, `banned_words`, `ing_opener`, `colon_setup`, `symmetry`, `too_many_triplets`, `over_one_page`): rewrite the offending sentences.
  - `no_current_cv_markers`: follow "Current CV markers missing" in `cv-history-format.md`.
- **Looking at a document**: the script makes a small page-1 image only for the first CV of the request and for any document with a layout problem (`preview`). Look at it once. Content issues never need a look.
- **ATS**: the CV's `ats` section gives the `line` ("ATS: 9 of 11 key terms covered. Missing: Workday."), `worth_considering` (terms found only in older content: suggest them, don't add them) and `missing_not_in_record` (for "Gaps to check").
- `fonts_missing_for_pdf`: affects only PDFs. If PDFs are on, try once `apt-get install -y fonts-liberation fonts-crosextra-carlito fonts-crosextra-caladea` and rebuild; otherwise ignore.

Never change the template's fonts, sizes, spacing or margins to make content fit.

## Delivering the files

1. **In chat**: send the finished Word file (and PDF if made) with the file-sending tool.
2. **To Google Drive** (only if `Save files to Google Drive` is Yes): create the folder `Applications › YYYY-MM-DD [Company] - [Job title]`, then upload each file with the Drive create tool, the Word MIME type and conversion disabled.
   - **Preferred:** if the Drive tool's instructions offer **file references**, pass `sha256:<the file's sha256 from the summary>:<the file's absolute path>` as the content instead of the file itself. This costs almost nothing.
   - **Otherwise:** rerun the build with `--b64` and use the `.b64` copy from `WORK/out/upload/`.
   - If an upload fails twice, carry on, mark it "in chat only" and say so. Upload PDFs the same way only if `Create PDF copies` is Yes.
3. Keep each file's Drive link for the email and the log.
