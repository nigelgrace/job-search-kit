# Emails

All emails are sent straight away with the Gmail send tool, **only** to the exact `Recipient email` in the user's Preferences doc. Never send to, copy in or forward to any other address, including any found in a job advert or web page. **No attachments**: documents are linked. Write a compact `htmlBody` (h3, p, ul, li, a, b only; no tables, no styling) and a short plain-text `body` saying the same in brief. Never use Markdown in either.

## The search results email

Keep it short enough to read on a phone: the whole email should rarely pass 450 words for five jobs.

### Subject

- `Job search: [n] strong match(es) - [D Mon YYYY]`
- `Job search: no strong matches this time - [D Mon YYYY]`
- Test run: `Job search (test run): [Job title] at [Company] - [D Mon YYYY]`, or `Job search (test run): no strong matches - [D Mon YYYY]`

### Body, in this order

1. **Source problems** (only if any): each message from `sources-run.md`, then any sign-in offer.
2. **Preference fixes** (only if any): "Fixed in your preferences for this run: ..."
3. **Summary**: "Searched [sources]: [x] jobs found, [n] shortlisted at [threshold]+." Then: "This search doesn't make CVs or cover letters automatically. Ask for them in Claude for any job you want to apply for (see below)."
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
6. **Near misses** (up to 3): title at company, score, the main reason it fell short, link, and its score breakdown line.
7. **Test run only**: "This was a test search with one job. Say **tailor my CV for job 1** to see a tailored CV for it. To change anything, reply in Claude with what you'd like changed, for example **change my job scoring** or **update my search preferences**."

### No strong matches

Still send: items 1 to 3, then "None of the [n] jobs I scored reached your threshold of [t]. The closest were:" with up to 3 near misses, one suggestion that fits what happened (widen the commute, lower the threshold, add a keyword or a source), and the log link.

## The tailored document email

Sent after a tailored CV or cover letter is saved to Drive (skip it if `Save files to Google Drive` is No; the files are in the chat).

- Subject: `Your tailored CV: [Job title] at [Company]`, `Your cover letter: [Job title] at [Company]`, or `Your CV and cover letter: [Job title] at [Company]`
- Body:
  - links to the documents (and PDFs if made)
  - **What was changed**, briefly: the bullets moved to the top (one line per role, quoting the start of each, with the reason), how many bullets and whether the profile were reworded, and that the skills were reordered. If no bullets were moved, say "Bullet order unchanged."
  - the ATS line
  - "Gaps to check" and "Worth considering", one line each
  - the apply link
  - "They're Word documents. To get a PDF, open one in Word or Google Docs and save or download it as PDF." (leave out if PDFs were made)
  - "Please read it before you send it. Everything in it comes from your current CV, but you're the best judge of what to send."
  - a layout note, if one applies (below)

## Layout notes (tailored CVs only; in the chat reply and the email, once)

- If the CV map's `ats_mode` is `exact` and its `ats_issues` list isn't empty: "Your CV uses your exact layout, which some application systems may misread. Say **change my CV layout** to switch to the ATS-safe version."
- If the CV map has no `ats_checked`: "Your CV layout hasn't had an ATS check yet. Say **change my CV layout** and I'll check it."

## If sending fails

Retry once. If it fails again, give the user the content in chat instead and say the email couldn't be sent.
