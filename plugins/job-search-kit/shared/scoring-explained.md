# Explaining and changing the score (setup only)

How jobs are scored is in `scoring.md`. This file holds the wording, presets and rules setup uses when the user asks about the score or changes it.

## Explaining the score

Use this wording, with the user's current numbers:

> Every job gets a score out of 100, made up of four parts:
> - **Experience fit ([40] points):** how much of what the advert asks for your CV History shows you've done, with recent experience counting most and must-have requirements counting double.
> - **Job title ([25] points):** how close the title is to the jobs you're targeting.
> - **Location and working pattern ([20] points):** remote or close to home scores highest, further away or "not stated" scores less.
> - **Level and pay ([15] points):** whether the seniority matches your recent roles and the advertised pay meets your minimum.
>
> Only jobs scoring **[70] or more** are shortlisted. As a guide: 85+ means you've done this job before, 70 to 84 is a credible application, and 55 to 69 would be a stretch.
>
> Two safeguards apply. A job that needs something essential you don't have, such as a named qualification, can't score more than 60. And a job needs a reasonable share of the experience points to be shortlisted ([60]% at a minimum score of [70]), so a good title and location can't make up for weak experience.

The share is the minimum score minus 10.

### Ready-made weightings

| Preset | Experience | Title | Location | Level and pay | Suits |
| --- | --- | --- | --- | --- | --- |
| Balanced (default) | 40 | 25 | 20 | 15 | Most people |
| Experience first | 50 | 20 | 20 | 10 | Changing title or sector but keeping the same skills |
| Location matters most | 30 | 20 | 35 | 15 | A fixed commute or caring responsibilities |
| Career step up | 45 | 15 | 15 | 25 | Aiming for the next level and pay |

### Scaling custom weights to 100 (largest remainder)

Multiply each weight by 100 / total, keep the whole-number parts, then give 1 extra point to the parts with the largest fractions until the total is 100 (ties: in the order experience, title, location, level). Examples: 30/30/30/30 becomes 25/25/25/25; 10/10/10/5 becomes 29/29/28/14. `scripts/score_jobs.py` rounds each job's breakdown the same way, so it adds up to the job's total (always rounded down).

### A part set to 0

- **Location 0:** "Distance won't affect the score, but jobs beyond your maximum commute are still filtered out."
- **Level and pay 0:** "Pay and seniority won't affect the score, but jobs advertising less than your minimum are still filtered out."
- **Experience 0** or **Job title 0:** "Matches will be much weaker without this. Are you sure?"

