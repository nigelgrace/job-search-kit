---
name: job-tracker
description: Keeps the Status of jobs in the user's Job Search Log up to date from chat, and lists where their applications stand. Use when the user says "I've applied for job 2", "applied for jobs 1 and 3", "I've applied for the Acme job", "mark job 3 as rejected", "I got an interview for job 2", "I've been offered the Finance Director job", "not interested in job 4", "update my job status", "what have I applied for", "show my applications" or "where am I with my applications".
---

# Job tracker

Update the **Status** of jobs in the user's job log from chat, and show where their applications stand. Quick and cheap: read only the columns needed, write only the Status and Status date, and never touch anything else.

Reference files are in the plugin's `shared/` folder, two levels up from this skill's folder (`../../shared/`). Read each once.

## 1. Check and find

1. `shared/connector-check.md`: Google Drive and Google Sheets.
2. `shared/drive-workspace.md`: find the `Job Search Log`. If it's missing, point the user to **job-search-setup**.
3. Read row 1 of `Shortlisted` and add any missing headers at the end (`shared/log-sheet.md`, "Logs from earlier versions"), so columns V, W and X exist.

## 2. Marking jobs

### The statuses

Only these five, exactly as written: **Applied**, **Interviewing**, **Rejected**, **Offer**, **Not interested**. Map everyday words to them:

| The user says | Status |
| --- | --- |
| applied, sent my application, put in for | Applied |
| got an interview, invited to interview, second round, assessment centre | Interviewing |
| rejected, turned down, heard back and it's a no, unsuccessful | Rejected |
| offered, got the job, made me an offer | Offer |
| not interested, not for me, skip it, ignore it | Not interested |

Anything else (for example "withdrew", "on hold"): ask which of the five to use, with tappable choices, plus Go back and Cancel.

### Steps

1. **Find each job** with section 2 of `shared/finding-the-job.md` (steps 1, 2, 4 and 5) ("job 2", "job 2 from Tuesday's search", "the Acme job", "the Head of Marketing job"). Read only columns B, C and Q of the matching row. Don't fetch the advert. If more than one row matches, ask which, with tappable choices showing title, company and date found.
2. **Date**: today, as `YYYY-MM-DD`, unless the user gives one ("I applied on Monday"): then that date.
3. **Write** column Q (Status) and column X (Status date) for each row, as two single-cell writes (Q and X aren't next to each other, so never write the range Q:X, which would blank the cells between). Use a batch write if the tool offers one.
4. **Reply** in one line per job: "Marked **Head of Marketing at Example Ltd** as **Applied** (12 Dec)." If it had a different status before, add "(was Interviewing)". Nothing more, unless the user asks.

Keep each row's previous Status and date in working notes. If the user says it was the wrong job, put them back and mark the right one.

Marked jobs never appear in a search again (`shared/log-sheet.md`, "Repeat-run rules"). Mention this only if the user asks, or when they mark a job **Not interested**: "It won't be shown again."

## 3. Listing applications

For "what have I applied for", "show my applications" and similar:

1. Read `Shortlisted` columns A, B, C, Q and X only (one batch).
2. Show the jobs that have a Status, grouped in this order: Offer, Interviewing, Applied, Rejected, Not interested. Newest Status date first within each group (rows with no date last). Up to 10 per group, then "and [n] more".
   - One line each: "Head of Marketing at Example Ltd · since 12 Dec"
3. Last lines:
   - "[n] jobs shortlisted in the last 30 days have no status yet." (from column A; leave this out if none)
   - A link to the log.
4. Nothing marked yet: "You haven't marked any jobs yet. When you apply for one, say **I've applied for job 2** and I'll keep track."

## Rules

- Write only columns Q and X. Never change any other cell, row or tab, and never add a `Runs` row.
- Use the five statuses exactly as written, so searches recognise them.
- Never email anyone.
- Never mention tools, files, columns or IDs to the user. Say "your job log".
