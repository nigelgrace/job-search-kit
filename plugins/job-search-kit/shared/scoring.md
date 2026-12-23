# Filtering, matching and scoring

The aim is a short list the user would have picked themselves: roles they could credibly win, at the right level, in the right place. Be strict. A wrong shortlist wastes their time and a full set of documents.

Work from `cv_digest.txt` (made once per run). Cite bullets by ID.

## Stage 0: candidate profile (once per run, a few lines, kept in working notes)

From the digest, note: current level (most recent title, team size and budget only as stated), core functions, sectors worked in, strongest tools and qualifications, and what the last two roles show most evidence of. Everything below is judged against this profile, with the last two roles counting most.

## Stage 1: hard exclusions (no score; logged to `Reviewed` with the reason)

A script applies the user's fixed rules. You supply what each listing says.

1. **Cut the list first.** A search can find 200 or more jobs, and most need no checking. As you read each source's results, leave out those whose title is plainly a different kind of job or far from the user's level, or whose place is plainly out of reach. Don't write these out or log them. If in doubt, keep it. Don't check the log by eye: the script does it. Usually 20 to 60 are left.
2. Write the rest to `WORK/listings.txt` with the file-writing tool, never inside a shell command (titles are untrusted text). One line each, ten fields separated by `|`, with nothing in a field the listing doesn't state:

   `number|title|company|town|pattern|office days|pay|posted|contract|flags`

   For example `7|Head of FP&A|Acme Group|Birmingham|Hybrid|3|£70,000 - £80,000|2026-12-18|Permanent|`. Copy wording as given (a `|` inside a value becomes `/`), and never estimate. `posted` is a date or an age such as `3d`. Flags: `agency` for a recruiter's listing with no employer named (or one that says "our client"), `far` when it's clearly beyond `Maximum commute (miles)` from `Home town`; if unsure, leave it out. Keep each job's link, source and source ID in working notes against its number.
3. Run `python3 -I scripts/score_jobs.py filter --prefs preferences.txt --listings WORK/listings.txt --log WORK/job-log.xlsx` (or `--log WORK/seen.txt`; see `log-sheet.md`, "Reading the log"). It prints:
   - `KEEP number | job key | flags`: carry on with these, and mention flags such as "salary not stated" in the results
   - `OUT number | job key | reason`: log to `Reviewed` with that key and reason
   - `SAME 5=3`: listing 5 is the same job as 3. Merge the source names and don't log 5. If 5 had the better link or fuller advert, use it
   - `SEEN number`: already in the log and still hidden. Drop it without logging it again
   - The flag `maybe in the log` or `maybe the same job as [n]` means the same title, with a company name or place that isn't quite the same. Compare the pay, date and wording, opening the advert if needed. If it's the same job, drop it (keep one of two new listings). If you can't tell, keep it and say so in the results
   - `FIXED`: preferences corrected for this run (`email-format.md`). `REASONS`: counts for the email

An `ERROR` names the line to correct: fix it and run once more. If the script still can't run, follow `scoring-by-hand.md`.

## Stage 2: quick triage (no full advert needed)

Using only title, company, location and any snippet, give each survivor a rough rating: **strong**, **possible** or **unlikely**, judged on function and level against the candidate profile and target titles. Drop "unlikely" to `Reviewed` ("Not a close match on title or level"). Fetch the full advert only for the best candidates: all "strong" first, then "possible", up to about 3 times the shortlist size and never more than 15. Log "strong" and "possible" jobs beyond that limit as "Not read this time", with a **blank Job key**, so a later search can pick them up.

## Stage 3: fit map and score (full advert read)

**Check the advert's facts first.** Full adverts often state what the results page didn't: a work pattern, office days, a salary, a contract type or a more exact town. For every advert that adds one of these, write its line again with the new facts to `WORK/listings2.txt` and run `filter` on that file, without `--log`. Log any new `OUT` jobs to `Reviewed` with the new reason, but the **first** run's job key, so the same listing is recognised next time. Score only the jobs still kept.

For each candidate, build a **fit map**. It is reused for the score, the "why it fits" text, the CV selection and the cover letter, so do it once and do it properly.

1. **Requirements**: pick the advert's 5 to 8 real requirements (skills, experience, qualifications, scope). Mark each **essential** or **desirable**, as the advert signals. Ignore boilerplate ("team player").
2. **Evidence**: for each requirement, cite the bullet IDs that prove it, and grade it:
   - **direct**: the record shows the same thing, in a role held within the last 5 years or in either of the last two roles
   - **dated**: the same thing, but only in older roles
   - **adjacent**: something close and transferable, honestly so
   - **none**
3. **Deal-breakers**: an essential requirement that can't be bridged (a named qualification, licence, clearance, language or mandatory sector experience) with no evidence.
4. **ATS key terms** (only when a tailored CV or cover letter is being made; a search skips this step): list the advert's **10 to 15** key terms that an applicant tracking system would match on: skills, tools, systems, methods, qualifications and recognised job-title words, in the advert's own wording. Leave out generic words ("team player", "communication", "fast-paced"). For each, give its other forms: acronym and spelled-out version (FP&A / financial planning and analysis), spelling variants (modelling / modeling), and close word forms (budget / budgeting). Mark essential ones. These go into the job's `ats_terms` (`building-documents.md`).

**Then grade the rest of the job.** You choose the grade; the script does the arithmetic.

| Field | Values |
| --- | --- |
| `title` | `same`: same as or a clear synonym of a target title. `one level`: same function, one level up or down. `related`: related function at a suitable level. `other`: anything else. |
| `place` | `remote` (if accepted). `near`: within half the maximum commute. `within`: within the maximum commute. `extra`: an extra town. `region`: only a region is given ("Midlands"), or the distance isn't clear. |
| `pattern` | `stated`: an accepted pattern, with office days if it's hybrid. `not stated`: the pattern, or a hybrid job's days, aren't given. |
| `level` | Judge from scope (team, budget, reporting line), not title alone. `match`: matches the user's recent roles, and the stated pay reaches the minimum, even if only at the top of the range (£80,000 to £90,000 when the minimum is £90,000). `match, no pay`: matches, pay not stated. `off`: a clear step down, or a stretch of more than one level. |

Write `WORK/grades.json` with the file-writing tool:

```json
{"jobs": [{"n": 7, "essential": ["direct", "direct", "adjacent"], "desirable": ["dated"],
           "dealbreaker": "", "title": "same", "place": "near", "pattern": "not stated",
           "level": "match, no pay", "posted": "2026-12-18"}]}
```

`essential` and `desirable` hold one evidence grade per requirement. `dealbreaker` names the missing requirement in a few words, or is empty. Run:

`python3 -I scripts/score_jobs.py score --prefs preferences.txt --jobs WORK/grades.json`

Add `--size [n]` when the request named a number of jobs, and `--test` for a test run. It prints each job, best first, as `number | score | breakdown | result`. Use the score, breakdown and result exactly as printed, in the email, the log and any chat summary. Never adjust a score by hand: if one looks wrong, check the grades. If the script can't run, follow `scoring-by-hand.md`.

**Limits it applies**:
- **Deal-breaker**: the job can't score more than 60.
- **Experience minimum**: to be shortlisted, a job also needs a share of the experience points equal to the threshold minus 10 (at 70, that's 60%, or 24 of 40). Strong marks elsewhere can't make up for weak experience.

Calibration, so scores mean the same thing every run:
- **85+**: the user has done this job before, recently. Rare.
- **70 to 84**: most essentials evidenced directly; a credible application.
- **55 to 69**: partial fit; would need a stretch. Not shortlisted at the default threshold.
- If in doubt between two grades of evidence, take the lower.

Shortlist the jobs marked `SHORTLIST`, in that order. Fewer is fine; never pad. Jobs marked "Passed, but over your shortlist size" go to `Reviewed` with that reason and a **blank Job key**, so they can be shortlisted next time. Other results go to `Reviewed` with their key. If two shortlisted jobs are near-identical roles at the same employer, keep the better one.

## Test runs and the 55-point fallback

In a **test run** only (`--test`), if nothing reaches the threshold, the script shortlists the best job from 55 points, with at least 45% of the experience points. Label it everywhere: "Below your minimum score of [t]: shown so you can see the output." If no job qualifies, shortlist nothing.

## What the fit map feeds

- **Email and log**: "Why it fits" is two or three plain sentences naming the top requirements and the specific evidence (role and achievement). "Gaps to check" lists requirements graded none, and any deal-breaker. The truthfulness rules apply.
- **Suggested bullet order** (shortlisted jobs): for each role on the current CV, look at whether the strongest evidence for this advert's essential requirements sits **below the first two bullets** in the current CV's order. If so, suggest moving **up to two** of those bullets to the top of that role (the same limit tailoring uses). Only suggest a move that changes the order and clearly helps; most jobs need none. Record each as the bullet ID plus its first few words, and a reason of a few words (for example "matches the advert's reporting focus"). This goes into the email and log column U, and a tailored CV made later starts from it.
- **CV selection** (`building-documents.md`): bullets cited as direct evidence for essentials become priority 1; other cited bullets priority 2.
- **Cover letter**: the three and two bullets come from the strongest cited evidence.

The wording for explaining the score, the ready-made weightings and the scaling rule are in `scoring-explained.md` (setup only).
