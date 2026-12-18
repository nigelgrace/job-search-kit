---
name: cv-data
description: Views and updates the user's master career record (the CV History doc) used by Job Search Kit. Use for "update my CV history", "add this achievement to my CV", "I've started a new job", "change my job title at X" or "what's in my CV history".
---

# CV data

The `CV History` Google Doc is the single source of truth about the user's career. Every CV, cover letter and fit summary in this plugin is built only from it.

Reference files are in the plugin's `shared/` folder, two levels up from this skill's folder (`../../shared/`). Read `cv-history-format.md` and `truthfulness.md` once before changing the record.

## First: check connections and find the file

1. Check the **Google Drive** and **Google Docs** connections (`shared/connector-check.md`).
2. Find the workspace and `CV History` (`shared/drive-workspace.md`). If either is missing, send the user to **job-search-setup** (CVs section).

## Reading the record (for other skills)

Other skills don't read the Doc line by line: they run `scripts/parse_cv_history.py` once (see `shared/prepare-once.md`), which numbers every role and bullet and reports any date it can't read. If it reports unreadable dates, tell the user which role to fix.

## Updating the record (user requests)

Small, specific changes go through this skill. A whole new CV goes through **job-search-setup** ("add my new CV"), which also updates which entries are on the current CV.

1. Understand the change, and ask for anything essential that's missing (for example the start month of a new job, or which role an achievement belongs to).
2. **Only record what the user says.** If they give a vague achievement ("I improved reporting"), ask once whether there's a number or concrete outcome. If not, record it as they said it. Don't embellish.
3. Suggest one or more theme tags for each new bullet and let the user change them. Ask: "Is this on your current CV?" Yes adds the `[current]` marker (and puts it where it appears on the CV); No keeps it in the record only. Keep all existing `[current]` markers and `also:` lines exactly as they are.
4. Back up the Doc (`shared/drive-workspace.md`), then make the change:
   - **One line**: a Docs replace edit, matching the line as it appears in the plain-text download.
   - **New role or several changes**: build the new version from the plain-text download. Before uploading, check that the new text contains no `\=`, `\&`, `\[` or `\]`; if it does, remove those backslashes first. Save it as a new version (same title) and move the old one to `Backups`.
5. **New job started**: add a new role block at the top with End `Present`, and ask whether the previous role's End should change from `Present` to a date, and whether the new role is on their current CV yet (`On current CV`).
6. If the change shifts the user's field or level (a new kind of role), ask whether to update `Sectors and role types` and `Target job titles` in their Preferences too.
7. Confirm what changed in one or two lines, with a link to the Doc.

## Answering questions

When asked "what's in my CV history" or similar, summarise it briefly (roles with dates, number of bullets, top skills) and link the Doc. Don't paste the whole document.

## Rules

- Never delete a bullet or role unless the user explicitly asks. Back up first.
- Never add facts the user hasn't stated (`shared/truthfulness.md`).
- Keep the Doc's labels and section markers intact so the other skills can read it.
