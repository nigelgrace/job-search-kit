# Job Search Log (Google Sheet)

In the `Job Search (Claude)` folder, with three tabs. Row 1 holds the headers.

## Tab `Shortlisted`

| Col | Header | Notes |
| --- | --- | --- |
| A | Date found | YYYY-MM-DD |
| B | Job title | |
| C | Company | "Agency: [name] (employer not named)" for agency listings |
| D | Location | |
| E | Work pattern | On-site / Hybrid (n days) / Hybrid (days not stated) / Remote / Not stated |
| F | Salary or rate | As advertised, or "Salary not stated" |
| G | Contract type | Permanent / Contract / Interim / Temporary / Not stated |
| H | Source | The source name; "Manual" for one-off requests; several joined with " + " |
| I | Date posted | YYYY-MM-DD or "Not stated" |
| J | Match score | 0 to 100 |
| K | Why it fits | One sentence |
| L | Apply link | Full address |
| M | CV file | "Not made" when written by a search; updated to the Drive link to the Word file (or "In chat only") when the user asks for a tailored CV |
| N | Cover letter file | As column M, for cover letters |
| O | Emailed | Yes / No / Failed |
| P | Job key | See below |
| Q | Status | Applied, Interviewing, Rejected, Offer or Not interested. Blank when written by a search. Set by the user, by hand or from chat with the `job-tracker` skill |
| R | Score breakdown | "Experience 34/40 · Title 25/25 · Location 14/20 · Level and pay 11/15". Add "(below threshold, test run)" when the 55-point fallback was used |
| S | ATS coverage | Filled in when a tailored CV is made: "9/11; missing: IFRS 16, Workday", or "11/11" |
| T | Source job ID | The source's own ID for the job where it has one (for example Indeed's job ID), so a tailored CV can fetch the full advert cheaply |
| U | Suggested bullet order | Written by a search, from the fit map: "r1b3 'Built a Power BI board pack...' and r1b4 'Saved £120k...' to top of r1 (reporting, cost focus)", or blank when no change is suggested. A tailored CV for this job starts from it |
| V | Search label | The search's date and time, `YYYY-MM-DD HH:MM`, exactly as written in that search's `Runs` column A. `Manual` for rows added for a pasted advert or link |
| W | Job number | The job's number in that search's email (1, 2, 3). Blank for manual rows |
| X | Status date | `YYYY-MM-DD`, written with the Status by the `job-tracker` skill. Blank if the Status was typed by hand |
| Y | Follow-up date | `YYYY-MM-DD`: the last time the user followed up on an application, or chose to keep waiting (`status-review.md`). Blank otherwise |

## Tab `Reviewed` (considered but not shortlisted)

A Date found · B Job title · C Company · D Location · E Source · F Date posted · G Match score (blank if not scored) · H Reason (short: "Below threshold (62)", "Not enough matching experience (18/40)", "Passed, but over your shortlist size (78)", "Not read this time", "Excluded company", "Too many office days (4)", "Posted 21 days ago", "Not a close match on title or level", "Salary below minimum") · I Apply link · J Job key (blank for "Passed, but over your shortlist size" and "Not read this time") · K Score breakdown (blank if not scored)

Duplicates within a run and jobs already in the log are not written again.

## Tab `Runs` (one row per run)

A Run date and time (`YYYY-MM-DD HH:MM`, the user's local time; a search's label in `Shortlisted` column V) · B Run type (Search / Test run / Manual / Review) · C Sources attempted · D Sources failed ("name: code and reason") · E Searches made · F Jobs found per source ("Indeed 64; Reed 23": the results actually returned, never a guess from the page size) · G After duplicates removed · H Excluded by rules · I Scored · J Shortlisted · K Files folder link · L Email sent (Yes/No) · M Notes (always include the towns searched: "Towns: York, Leeds, Harrogate, remote", and any search that failed and worked on a retry) · N Last row used in Shortlisted · O Last row used in Reviewed

Columns N and O let the next run read only recent rows. Every run writes them, including `Manual` runs: take the last row from the append result of this run's `Shortlisted` and `Reviewed` writes. If this run wrote no rows to a tab, copy that column from the previous `Runs` row.

A `Review` row (`status-review.md`) records a job log review: A the date and time, B `Review`, M a short note, N and O copied from the previous row, everything else blank. The latest `Review` row decides when the next review is offered. "My last search" ignores `Review` and `Manual` rows (`finding-the-job.md`).

## Missing headers

Before the first write of a run, read row 1 of each tab (one call each, or one batch). If any header listed above is missing, read `log-upgrades.md` and add it first. Never move or overwrite existing columns: the user's Status entries stay where they are.

## Job key

`company | job title | first word of the town` ("burton" for Burton-on-Trent), all lower case, punctuation and "Ltd", "Limited", "plc" and "LLP" removed, spaces collapsed: `acme group | head of fpa | birmingham`. Agency with no employer: `agency:[agency name] | ...`.

Two listings are the same job when the keys match, or the company matches and the titles differ only by filler ("Senior", "UK", a reference number) in the same town. The script compares the full company, title and location columns where it can, so keys written by earlier versions still match.

## Reading the log at the start of a run

1. Read the `Runs` tab with the Sheets get-values tool (it is short).
2. Get the jobs already seen, in the way that suits this Claude app. Look at how the `Preferences` download arrived:
   - **Saved as a file**: download the log with the Drive download tool (`exportMimeType: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`) and copy it to `WORK/job-log.xlsx`. Don't open or print it: the filter script reads it and applies the rules below.
   - **Returned as text in the chat**: don't download the log, because it would fill the chat. Read `Shortlisted!P2:Q` and `Shortlisted!A2:A`, and `Reviewed!J[start]:J`, where [start] follows the `Reviewed` last-row figure of the last run before the hide period (if there's no figure, read `Reviewed!A2:A` and `Reviewed!J2:J`). Write the keys that are still hidden to `WORK/seen.txt`, one per line, with the file-writing tool.

Never read whole tabs into the chat.

## Repeat-run rules

- Status Applied, Interviewing, Rejected, Offer or Not interested: always skip.
- Any other key seen within the hide period (either tab): skip.
- `Reviewed` rows with a blank key never hide a job: those jobs passed, or were never read, so they can be shortlisted later. A job may appear there more than once.
- Older than that: allow again (it may be a repost). If shortlisted again, add a new row.

## Writing

Append all rows for a tab in **one** call each: `Shortlisted!A1`, `Reviewed!A1`, `Runs!A1`. Keep `Reviewed` rows terse. If the log can't be written, carry on and say so in the chat summary.

## Search rows and job numbers

Every `Shortlisted` row a search writes carries the search's label (column V, the same value as its `Runs` column A) and the job's number in the email (column W). "Job 2 from my last search" is the row with that search's label and job number 2, wherever it sits in the sheet, so sorting, filtering or manual rows added in between never change it. `shared/finding-the-job.md` uses this.

Rows are still written in the email's numbering order (job 1 first). If no row has a search's label, see `log-upgrades.md`.

## Updating a row when documents are made later

When the user asks for a tailored CV or cover letter for a job already in `Shortlisted`, update that row's column M or N (and S for a CV) with one write to those cells. Don't add a second row for the same job. Add one `Runs` row of type `Manual`.

A tailored CV or cover letter for a job not in the log (a pasted advert or link) adds one `Shortlisted` row with Source `Manual`, column V `Manual` and column W blank, plus one `Runs` row of type `Manual`.

## Updating the Status from chat

In job rows, the `job-tracker` skill writes only columns Q (Status), X (Status date) and Y (Follow-up date), as single-cell writes (never the range Q:X). Its only other writes are missing header cells in row 1 ("Missing headers" above), and one `Runs` row for a job log review (`status-review.md`), which uses the same Status writes.

