# Preferences doc: format, defaults and checks

Blank template: `templates/Preferences.txt`. Setup uploads it as the Google Doc `Preferences` and fills it in. One setting per line, `Label: value`. Ignore lines starting `Help:` and headings starting `==`.

## Reading it

- Remove a backslash in front of punctuation (for example `FP\&A` is `FP&A`, `\==` is `==`) before matching labels or using values.
- Match labels without regard to case or spacing.
- Lists are comma-separated; trim items and drop empty ones.
- Numbers: strip `£ $ € ,` and spaces; `60k` is 60000; `£500/day` is 500.
- Yes/No: accept yes, y, true, on / no, n, false, off.
- A label that appears twice: use the last and mention it.
- JOB SOURCES is a run of blocks, each starting `Source:` (fields in `sources-setup.md`).
- A setting that is missing altogether (for example in a doc made by an older version) takes its default silently. The exception is the two chat-name lines: if both are missing, chats aren't named and the user is asked once (`chat-names-ask.md`).

## Settings

| Label | Default | Required | Check |
| --- | --- | --- | --- |
| Recipient email | none | Yes | Looks like `name@domain.tld`. |
| Country | United Kingdom | Yes | Map to a two-letter code (GB, IE, US ...). Unrecognised: ask in setup, stop in a run. |
| Spelling | UK English | Yes | UK English or US English. |
| Sectors and role types | none | No | Free text. Used by setup to choose sources and by matching as context. |
| Target job titles | none | Yes | At least one. |
| Search keywords | derived | No | If blank, derive 3 to 6 broad keywords (`sources-run.md`). |
| Contract type | Permanent | Yes | Permanent, Contract or Both. |
| Minimum salary | none | If Permanent or Both | Positive number. Under 1000 was probably typed in thousands: check in setup; in a run, treat as thousands and say so. |
| Minimum day rate | none | If Contract or Both | Positive number. |
| Work patterns | Hybrid, Remote | Yes | Any of On-site, Hybrid, Remote. |
| Maximum office days per week | 3 | No | 0 to 5. |
| Maximum posting age (days) | 14 | No | 1 to 60. |
| Home town | none | Yes | A real place. One clear misspelling: correct it and say so. |
| Maximum commute (miles) | 30 | No | 1 to 200. |
| Extra towns | none | No | Real places. |
| Excluded companies / locations / title words | none | No | Lists. |
| Exclude agency listings | No | No | Yes/No. |
| Shortlist size | 5 | No | 1 to 10. |
| Score threshold | 70 | No | 0 to 100. |
| Weight - experience fit / job title match / location and work pattern / seniority and salary | 40 / 25 / 20 / 15 | No | If they don't total 100, scale them to 100 and say so. All zero: use defaults. |
| Hide previously seen jobs for (days) | 30 | No | 0 to 365. |
| Search cap | 12 | No | 1 to 30. |
| Search cap with browser sources | 24 | No | 1 to 60. Applies when any enabled source is a browser source. |
| CV target pages | 2 | No | 1 to 4. |
| CV maximum pages | 3 | No | At least the target, at most 4. |
| Earlier career cut-off (years) | 12 | No | 3 to 40. |
| Create PDF copies | No | No | Yes/No. |
| Save files to Google Drive | Yes | No | Yes/No. |
| Chat name for job searches | Job Search {date} | No | Up to 60 characters once filled in, or `Off`. Placeholder `{date}`. See `chat-names.md`. |
| Chat name for tailored CVs | CV - {company} - {job title} | No | Up to 60 characters once filled in, or `Off`. Placeholders `{company}`, `{job title}`, `{date}`. |
| Review open jobs every (days) | 7 | No | 1 to 90, or `Off` (no review offered after a search). See `status-review.md`. |
| Suggest a follow-up after (days) | 21 | No | 7 to 90, or `Off` (no follow-ups suggested in a review). See `status-review.md`. |
| Check my emails for job updates | blank | No | Yes/No. Blank: asked at the next review (`status-review.md`). |
| Job sources | none | At least one enabled, for a search run | See `sources-run.md`. |

Out-of-range numbers are moved to the nearest allowed value and reported.

## Checking at the start of a run

1. Collect every problem before reporting, so the user can fix them in one go.
2. **Fix and report** anything with an obvious safe fix (number formats, ranges, weights, one clear place-name correction). List these in the email and chat as "Fixed in your preferences for this run". Don't rewrite the Doc during a run.
3. **Stop** if a required value is missing or unreadable. Say exactly which line to fix, with an example, and link the Doc: "Fix that line in your Preferences document, then run job-search again. Or run job-search-setup and choose Preferences."
4. If most labels are missing, the Doc is damaged: recommend job-search-setup, Preferences section.
5. Lines you don't recognise are ignored; mention them once.
