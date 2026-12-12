# Filtering, matching and scoring

The aim is a short list the user would have picked themselves: roles they could credibly win, at the right level, in the right place. Be strict. A wrong shortlist wastes their time and a full set of documents.

Work from `cv_digest.txt` (made once per run). Cite bullets by ID.

## Stage 0: candidate profile (once per run, a few lines, kept in working notes)

From the digest, note: current level (most recent title, team size and budget only as stated), core functions, sectors worked in, strongest tools and qualifications, and what the last two roles show most evidence of. Everything below is judged against this profile, with the last two roles counting most.

## Stage 1: hard exclusions (no score; logged to `Reviewed` with the reason)

Apply in order and record the first that applies:

1. Already seen (repeat-run rules in `log-sheet.md`). Skip silently.
2. Duplicate of another listing in this run. Keep the one with the most detail and merge the source names. Aggregators repeat other sites, so match on company + title + town, not on links.
3. Company in `Excluded companies` (ignore case and "Ltd", "plc", "Limited", "Group").
4. Location in `Excluded locations`.
5. Title contains an `Excluded title words` entry.
6. Agency listing with no employer named, when `Exclude agency listings` is Yes. An agency listing is one from a recruiter (Michael Page, Hays, Robert Half, Reed, Robert Walters and similar) or one that says "our client".
7. Posted more than `Maximum posting age (days)` ago. No date: keep, mark "date not stated".
8. Work pattern stated and not in `Work patterns`.
9. Hybrid with more office days stated than `Maximum office days per week`. Not stated: keep, flag "days on site not stated".
10. Salary stated with its top below `Minimum salary`, or day rate below `Minimum day rate`. Not stated: keep, flag "salary not stated". Never estimate.
11. Contract type clearly stated and not what the user wants.
12. Clearly beyond `Maximum commute (miles)` from `Home town`, not in `Extra towns` and not remote. If unsure, keep.

## Stage 2: quick triage (no full advert needed)

Using only title, company, location and any snippet, give each survivor a rough rating: **strong**, **possible** or **unlikely**, judged on function and level against the candidate profile and target titles. Drop "unlikely" to `Reviewed` ("Not a close match on title or level"). Fetch the full advert only for the best candidates: all "strong" first, then "possible", up to about 3 times the shortlist size and never more than 15.

## Stage 3: fit map and score (full advert read)

For each candidate, build a **fit map**. It is reused for the score, the "why it fits" text, the CV selection and the cover letter, so do it once and do it properly.

1. **Requirements**: pick the advert's 5 to 8 real requirements (skills, experience, qualifications, scope). Mark each **essential** or **desirable**, as the advert signals. Ignore boilerplate ("team player").
2. **Evidence**: for each requirement, cite the bullet IDs that prove it, and grade it:
   - **direct**: the record shows the same thing, in the last two roles or within the earlier-career cut-off
   - **dated**: direct, but only in roles past the cut-off, or more than two roles ago
   - **adjacent**: something close and transferable, honestly so
   - **none**
3. **Deal-breakers**: an essential requirement that can't be bridged (a named qualification, licence, clearance, language or mandatory sector experience) with no evidence.
4. **ATS key terms** (only when a tailored CV or cover letter is being made; a search skips this step): list the advert's **10 to 15** key terms that an applicant tracking system would match on: skills, tools, systems, methods, qualifications and recognised job-title words, in the advert's own wording. Leave out generic words ("team player", "communication", "fast-paced"). For each, give its other forms: acronym and spelled-out version (FP&A / financial planning and analysis), spelling variants (modelling / modeling), and close word forms (budget / budgeting). Mark essential ones. These go into the job's `ats_terms` (`building-documents.md`).

Score out of 100 with the user's weights:

| Component | Default | How to score |
| --- | --- | --- |
| Experience fit | 40 | Points per requirement: direct 1, dated 0.6, adjacent 0.4, none 0. Essentials count double. Share of the maximum, times the weight. If there is a deal-breaker, cap this component at half. |
| Job title match | 25 | 1.0 same as or a clear synonym of a target title. 0.7 same function, one level up or down. 0.4 related function at a suitable level. 0 otherwise. |
| Location and work pattern | 20 | 1.0 remote (if accepted) or within half the commute in an accepted pattern. 0.7 within the commute. 0.5 pattern or days not stated. 0.3 an extra town. |
| Seniority and salary | 15 | Judge level from scope (team, budget, reporting line), not title alone. 1.0 level matches the user's recent roles and pay stated at or above the minimum. 0.7 level matches, pay not stated. 0.3 a clear step down, or a stretch of more than one level. |

**Keep the breakdown.** Record each part's points as a whole number, using the largest-remainder rounding below so the parts add up exactly to the total. Show it as `Experience 34/40 · Title 25/25 · Location 14/20 · Level and pay 11/15`, with the user's own weights as the maximums (leave out any part whose weight is 0). It goes in the email, the log and any chat summary.

Calibration, so scores mean the same thing every run:
- **85+**: the user has done this job before, recently. Rare.
- **70 to 84**: most essentials evidenced directly; a credible application.
- **55 to 69**: partial fit; would need a stretch. Not shortlisted at the default threshold.
- Don't round up to reach the threshold. If in doubt between two grades of evidence, take the lower.

Shortlist the jobs at or above `Score threshold`, highest first, up to `Shortlist size`. Fewer is fine; never pad. Ties go to the newer posting. If two shortlisted jobs are near-identical roles at the same employer, keep the better one.

## Test runs and the 55-point fallback

In a **test run** only (`job-search`, "Test run"), if nothing reaches the threshold but the best job scores **55 or more**, shortlist that one job anyway and label it everywhere: "Below your minimum score of [t]: shown so you can see the output." If nothing scores 55 or more, shortlist nothing.

## What the fit map feeds

- **Email and log**: "Why it fits" is two or three plain sentences naming the top requirements and the specific evidence (role and achievement). "Gaps to check" lists requirements graded none, and any deal-breaker. The truthfulness rules apply.
- **Suggested bullet order** (shortlisted jobs): for each role on the current CV, look at whether the strongest evidence for this advert's essential requirements sits **below the first two bullets** in the current CV's order. If so, suggest moving **up to two** of those bullets to the top of that role (the same limit tailoring uses). Only suggest a move that changes the order and clearly helps; most jobs need none. Record each as the bullet ID plus its first few words, and a reason of a few words (for example "matches the advert's reporting focus"). This goes into the email and log column U, and a tailored CV made later starts from it.
- **CV selection** (`building-documents.md`): bullets cited as direct evidence for essentials become priority 1; other cited bullets priority 2.
- **Cover letter**: the three and two bullets come from the strongest cited evidence.

The wording for explaining the score, the ready-made weightings and the scaling rule are in `scoring-explained.md` (setup only).
