# CV History doc: format and rules

Blank template: `templates/CV History.txt` (plugin root). Stored in Drive as the Google Doc `CV History`.

## Structure

Sections are marked `== NAME ==`: CONTACT, PROFILE, KEY SKILLS, QUALIFICATIONS, EDUCATION, CAREER HISTORY, OTHER, CONFIRMED DECISIONS.

### Current-CV markers
Everything on the user's **current CV** (the one they'd send today) is marked, word for word and in its order:

- **CONTACT**: `Current CV: [file name], given YYYY-MM-DD, [n] pages`
- **PROFILE**: `Profile:` is the current CV's profile. Older ones are kept as `Earlier profile:` lines.
- **KEY SKILLS**: `Skills on current CV:` (in its order) and `Other skills:` (only on older CVs)
- **QUALIFICATIONS, EDUCATION and OTHER**: current lines start with `[current]`
- **Each role**: `On current CV: Yes | No` and `Shown on current CV as: Full | One line`
- **Bullets**: those on the current CV start with `[current]`, in its exact wording and order. A different wording of the same achievement from an older CV goes beneath it as an indented `- also:` line. Bullets only on older CVs have no `[current]` marker.

```
Role: Head of FP&A
Company: Example Group Ltd
Location: London
Start: Mar 2021
End: Present
Employment type: Interim
On current CV: Yes
Shown on current CV as: Full
Summary: One-line scope statement (team size, remit) taken from the user's CVs.
Bullets:
- [current][FP&A][systems] Replaced a spreadsheet budget with a new planning system, cutting the cycle from 12 to 6 weeks.
    - also: [FP&A] Rebuilt the budgeting process in a planning tool, halving the cycle time.
- [current][leadership] Led a team of 8 across two sites.
- [cost] Renegotiated supplier contracts.
```

Other rules:
- One block per role. If someone held two titles at one company, use one block per title, both with the same company.
- Every bullet has one or more theme tags at the start (`[current]` is a marker, not a theme). Tags never appear in output.
- Dates: `Mon YYYY`. If only a year is known, write `YYYY` and add a line to CONFIRMED DECISIONS saying the month is unknown.
- CONFIRMED DECISIONS holds lines like `Example Ltd end date: Jun 2019 (confirmed 2026-01-15; older CV said Jul 2019)`. Check here before asking the user about any conflict.

## Building it from several CVs (first setup)

1. Extract the text of every CV the user supplies, each once (.docx with python-docx; PDF with pdftotext or pypdf; Google Docs as plain-text downloads, see `drive-workspace.md`). For a scanned PDF with no text layer, say so and ask for a text-based version, or offer to read it visually page by page.
2. **Ask which one is the current CV** ("the one you'd send today"). Its page count goes on the `Current CV:` line (count it by converting it to PDF, or ask).
3. Line up roles across CVs by company plus overlapping dates.
4. **Bullets**: start from the current CV's bullets, in its order and wording, all marked `[current]`. For each achievement from an older CV:
   - The same achievement in different words becomes an `also:` line under the current bullet.
   - A different achievement is added unmarked.
   - Different numbers for the same thing (for example £120k against £150k) are a conflict.
5. **Roles, skills, qualifications, education, other and profile**: mark what's on the current CV, keep the rest unmarked (or on `Other skills` / `Earlier profile`). Record how the current CV presents each role: in full, or as one line.
6. **Conflicts to raise** (one question each, batched in groups of up to 5 with AskUserQuestion where possible, otherwise as a numbered list in chat): different dates, different job titles, different numbers for one achievement, different company names (other than an obvious abbreviation). Offer the competing versions as options and say which CV each came from and how old it is. The current CV's version is the suggested answer.
7. **Untidy history to raise**: overlapping roles (normal for interim, consultancy and portfolio work, but confirm), a role marked Present that has a later role after it, gaps over 6 months (ask only whether to mention them; never invent an explanation), year-only dates.
8. Record every answer in CONFIRMED DECISIONS. Never fill a gap with a guess. If the user doesn't know, leave the field blank and note it in CONFIRMED DECISIONS.

## Updating with a new CV ("add my new CV")

Back up the doc first. Then compare the new CV with what's marked `[current]`:

1. **Still there, same wording**: keep `[current]`.
2. **Same achievement, new wording**: the new wording becomes the `[current]` bullet, and the previous wording moves to an `also:` line beneath it.
3. **New on this CV**: add it, marked `[current]` (new roles, bullets, skills, qualifications and so on).
4. **No longer on the new CV**: **remove its `[current]` marker** (bullet unmarked; role `On current CV: No`; skill moved to `Other skills`; profile moved to `Earlier profile`). Keep the entry: it's still the user's real history.
5. **Order and presentation**: put current bullets in the new CV's order, and update `Shown on current CV as` for each role.
6. Update the `Current CV:` line (file name, date, pages).
7. Raise conflicts as above.
8. Tell the user in a few lines: "Now on your current CV: [n] roles, [n] bullets. Added: [list]. No longer on it (kept in your history): [list]."

## Current CV markers missing

A record made before version 0.5 has no markers (`parse_cv_history.py` reports `current_markers: 0`). When that happens, **stop before doing anything else**, including job searches:

> "Before I can search for jobs or tailor anything, I need your latest CV so I can mark what's on it. Please attach it, or give me its Google Docs link."

Then follow "Updating with a new CV" (every entry starts unmarked, so everything on the attached CV gets marked, with new items added). Save, re-parse, and only then carry on with what the user asked for.

## Using the record

Other skills never read this doc line by line. They run `parse_cv_history.py` once, which:
- numbers every role (`r1` = most recent), bullet (`r1b3`) and older wording (`r1b3a1`)
- records what's on the current CV
- marks roles that ended more than the user's cut-off ago as earlier career (measured from the **end** date; a role the user is still in never is)

How CVs and letters are built from it is in `building-documents.md`.
