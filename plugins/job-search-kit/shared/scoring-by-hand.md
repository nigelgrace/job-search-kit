# Filtering and scoring without the script

Read this only if `scripts/score_jobs.py` can't run. Apply the same rules by hand, then carry on with `scoring.md`.

## Hard exclusions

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

**Job keys** are described in `log-sheet.md`.

## Points

| Component | Default | How to score |
| --- | --- | --- |
| Experience fit | 40 | Points per requirement: direct 1, dated 0.6, adjacent 0.4, none 0. Essentials count double. Share of the maximum, times the weight. With a deal-breaker, no more than half. |
| Job title match | 25 | `same` 1.0, `one level` 0.7, `related` 0.4, `other` 0. |
| Location and work pattern | 20 | `remote` 1.0. Pattern stated: `near` 1.0, `within` 0.7, `extra` 0.3, `region` 0.5. Pattern not stated: `near` 0.6, `within` 0.4, `extra` 0.3, `region` 0.5. |
| Seniority and salary | 15 | `match` 1.0, `match, no pay` 0.7, `off` 0.3. |

1. Use the user's weights, scaled to 100 if they don't add up to it.
2. Add the four exact figures and round the total **down**: 69.6 is 69.
3. Make the parts add up to that total: round each part down, then give 1 point each to the parts with the largest fractions (ties: experience, title, location, level).
4. Show it as `Experience 34/40 · Title 25/25 · Location 12/20 · Level and pay 11/15`, with the user's weights as the maximums. Leave out any part whose weight is 0.
5. **Deal-breaker**: if the total is over 60, make it 60 and add "(capped at 60: [deal-breaker])" to the breakdown.
6. **Shortlist** a job only if its total is at or above `Score threshold` **and** its share of the experience points is at least the threshold minus 10, as a percentage (at 70, 60%). Skip the second test if the experience weight is 0. Highest first; ties go to the newer posting; stop at `Shortlist size`.
7. Reasons for `Reviewed`: "Below threshold (62)", "Not enough matching experience (18/40)", or "Passed, but over your shortlist size (78)".
8. **Test run**: if nothing passes, use 55 in place of the threshold for both tests in step 6, and shortlist the best job only.
