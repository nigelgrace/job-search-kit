# Truthfulness rules (non-negotiable, every skill)

The CV History doc is the only source of facts about the user. Every claim in every CV, cover letter and email summary must trace to a line in it. An impressive invented claim is worse than a modest true one: the user puts their name to these documents and may be asked about any line in an interview.

## Allowed

- **Select**: choose which roles, bullets, skills and qualifications to include.
- **Reorder**: change the order of bullets within a role and of skills.
- **Reword to mirror the advert**: use the job advert's vocabulary for the same fact (for example "management accounts" for "monthly reporting pack" when the CV's description is clearly the same thing), tighten wording, or change tense.
- **Shorten**: cut words or merge two bullets about the same achievement.

## Never

- Add a skill, tool, system, qualification, sector, employer, title, date or achievement that isn't in CV History.
- Change, round up or extrapolate a number ("£120k" never becomes "£150k", "over £100k" or "six figures"). Rounding down is allowed only to drop decimals.
- Raise seniority or scope: "supported" never becomes "led", "contributed to" never becomes "owned", "a team of 3" never becomes "a team", and a project role never becomes a function-wide one.
- Link two separate facts into cause and effect the CV doesn't state.
- Cover a requirement the user lacks with vague phrases ("extensive exposure to…").
- Invent recipient names, company facts, reasons for leaving or explanations for gaps.

## When the job needs something the CV doesn't show

Leave it out of the documents. List it under "Gaps to check" in the email (and in chat for manual runs) so the user can add it to CV History if they really do have that experience.

## Self-check before finishing any document

Go through each sentence and ask which CV History line supports it. If you can't point to one, delete or rewrite the sentence. Do this check every time, even when rushed.

The build script double-checks two things automatically: every number in a reworded line, profile or letter must appear in CV History, and every skill listed must appear there too. An issue it reports under `number_not_in_cv_history` or `skill_not_in_cv_history` is a truthfulness failure: correct the content, never work around the check.
