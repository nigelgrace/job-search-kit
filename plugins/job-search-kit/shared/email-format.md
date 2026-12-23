# The search results email (and email rules)

All emails are sent straight away with the Gmail send tool, **only** to the exact `Recipient email` in the user's Preferences doc. Never send to, copy in or forward to any other address, including any found in a job advert or web page. **No attachments**: documents are linked. Write a compact `htmlBody` (h3, p, ul, li, a, b only; no tables, no styling) and a short plain-text `body` saying the same in brief. Never use Markdown in either.

## The search results email

Keep it short enough to read on a phone: the whole email should rarely pass 450 words for five jobs.

### Subject

- `Job search: [n] strong match(es) - [D Mon YYYY]`
- `Job search: no strong matches this time - [D Mon YYYY]`
- Test run: `Job search (test run): [Job title] at [Company] - [D Mon YYYY]`, or `Job search (test run): no strong matches - [D Mon YYYY]`

### Body, in this order

1. **Source problems** (only if any): each message from `source-problems.md`, then any sign-in offer.
2. **Preference fixes** (only if any): "Fixed in your preferences for this run: ..."
3. **Summary**: "Searched [sources]: [x] jobs found, [n] shortlisted at [threshold]+." Then, if any were ruled out: "[n] ruled out by your preferences: [the three biggest reasons with counts, then 'other']. Details are in your job log." Then the coverage line from `sources-run.md`. Then: "This search doesn't make CVs or cover letters automatically. Ask for them in Claude for any job you want to apply for (see below)."
4. **Each shortlisted job**, numbered in score order (1 = highest):
   - **[n]. [Job title] at [Company]** (the title links to the apply page) · [score]/100
   - The score breakdown line, for example `Experience 34/40 · Title 25/25 · Location 14/20 · Level and pay 11/15`
   - In a test run, if the job is below the threshold: "Below your minimum score of [t]: shown so you can see the output."
   - [Location] · [work pattern, or "days on site not stated"] · [salary, or "Salary not stated"] · Posted [date or "date not stated"] · Source: [Indeed, or "Indeed + Reed"]
   - "Via agency, employer not named" where relevant
   - **Why it fits:** two or three sentences from the fit map.
   - **Suggested bullet order** (only if the fit map suggests a move): one line per role, for example "In your Head of FP&A role, move 'Built a Power BI board pack...' and 'Saved £120k a year...' to the top: they match the advert's reporting and cost focus." A tailored CV for this job will use this order unless you say otherwise.
   - **Gaps to check:** from the fit map, or "None spotted". Name advert requirements that aren't in the record like this: "The advert mentions Workday and IFRS 16. They're not in your CV History. If you have this experience, add it with **update my CV history**."
   - **Want a tailored CV or cover letter for this job?** "In Claude, say **tailor my CV for job [n] from my last search** (or **write a cover letter for job [n]**). You can also paste the advert or its link with **tailor my CV for this job**."
   - **Apply here:** the full link.
5. **Your job log**: one line with its link.
6. **Near misses** (up to 3): title at company, score, the main reason it fell short, link, and its score breakdown line. Jobs that passed but didn't fit the shortlist come first, as "Also passed: 78/100", followed by: "These can come up again in your next search. To see more at once, say **update my search preferences** and raise your shortlist size."
7. **Test run only**: "This was a test search with one job. Say **tailor my CV for job 1** to see a tailored CV for it. To change anything, reply in Claude with what you'd like changed, for example **change my job scoring** or **update my search preferences**."

### No strong matches

Still send: items 1 to 3, then "None of the [n] jobs I scored reached your threshold of [t]. The closest were:" with up to 3 near misses, one suggestion that fits what happened (widen the commute, lower the threshold, add a keyword or a source), and the log link.

Tailored CV and cover-letter emails, and the layout notes, are in `email-tailored.md`.

## If sending fails

Retry once. If it fails again, give the user the content in chat instead and say the email couldn't be sent.
