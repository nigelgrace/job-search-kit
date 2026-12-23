# Job Search Kit for Claude

Your own job-search assistant. Say **run job search** and Claude will:

1. Search the job sites you've chosen.
2. Remove anything that doesn't fit your preferences (location, salary, days in the office, companies to avoid and so on).
3. Match each job against your career history and shortlist only the strong ones (up to 5 by default).
4. Log every job in a Google Sheet, and email you a numbered summary: why each job fits, anything to check, and a link to apply.

Then, for any job you want to apply for, say **tailor my CV for job 2** (or paste an advert) and Claude makes a tailored CV, and a cover letter if you want one, in your own CV's layout.

**A tailored CV is your full current CV, tweaked.** Everything on your current CV stays, in the same order. Claude rewords bullets and your profile to fit the role, moves up to two bullets per job to the top, and reorders your skills. **It never makes anything up**: it never adds skills, results or numbers that aren't in your career record, and a built-in check catches any that slip in. Strong points from older CVs are only suggested, never added unless you ask.

## What you need

- A Claude plan that allows plugins and connectors.
- A **Google account**, connected to Claude four times: **Gmail**, **Google Drive**, **Google Sheets** and **Google Docs**. Setup shows you how. This kit doesn't work with Outlook or other email providers.
- Your CVs (Word or PDF), including older ones if you have them.
- About 15 to 20 minutes for setup.
- The **Claude desktop app** if you want to search sites that Claude reaches through its built-in browser (Totaljobs, CV-Library, LinkedIn and others). Indeed, Reed and a few more work in any Claude app.

## Install

1. In Claude, open **Customize**, then **Plugins**.
2. Click **Add**, then **Add marketplace**, and enter `nigelgrace/job-search-kit`.
3. Find **job-search-kit** in that marketplace and install it.
4. If you've used an older job-search or cover-letter skill in Claude, or an earlier version of this kit, remove it first so they don't clash.

**Updates:** new versions arrive through the marketplace. Use **Check for updates**, or turn on **Sync automatically**. After an update, Claude may show a notice that executable files or settings may have changed. That's normal after any update and nothing needs doing.

**Sent the file instead?** In Claude, open **Customize**, then **Plugins**, click **Add**, then **Upload plugin**, and choose `job-search-kit.zip`.

**Using Claude Code?** Run `/plugin install job-search-kit --marketplace nigelgrace/job-search-kit`.

## First-time setup

In a new chat, type:

> **run job-search-setup**

Claude will:
- Help you connect **Gmail**, **Google Drive**, **Google Sheets** and **Google Docs** (click Connect and sign in when asked).
- Ask for your CVs (current and older ones), ask which is your **current CV**, and merge them into one master career record, checking with you anything that doesn't match between versions.
- Ask which CV has the layout you like, then copy it exactly for every future CV and cover letter. You'll see a sample to approve.
- Ask what you're looking for: job titles, salary, location, commute, days in the office, companies to avoid.
- Offer you a list of job sites that suit your field, and test each one you pick.
- Explain how jobs are scored and let you change it.
- Ask what to call new chats, for example **Job Search 2026-12-12** for a search and **CV - Example Ltd - Head of Marketing** for a tailored CV.
- Send a test email to check your results will reach you.
- Offer a **quick test search** that finds just one job, so you can see what results look like, and then a tailored CV for it if you'd like.

Everything is saved in a folder called **Job Search (Claude)** in your Google Drive. You can stop at any point and carry on later.

## Everyday use

| Say this | What happens |
| --- | --- |
| **run job search** | Search, shortlist, log and email you the best matches |
| **run a job search for 2 jobs** | The same, with a different number of jobs for this search only |
| **run a test job search** | A quick one-job search |
| **tailor my CV for job 2** | A tailored CV for job 2 from your last search (any number), with the offer of a cover letter |
| **write a cover letter for job 2** | A cover letter for that job |
| **I've applied for job 2** | Marks it Applied in your job log (also: "I got an interview for job 2", "rejected", "offer", "not interested") |
| **what have I applied for** | A short list of your applications, grouped by where they stand |
| **review my job log** | Go through your open jobs and update where each one stands |
| **draft a follow-up for job 2** | A short message for you to send to an employer who hasn't replied. Say **I've followed up on job 2** once it's sent |
| **tailor my CV for this job** (with the advert or a link) | A tailored CV for any other job |
| **add my new CV** | Updates your current CV in your career record |
| **run job-search-setup** | Set up, or change anything |

### Changing things

Say any of these and Claude goes straight to the right step:

| To change | Say |
| --- | --- |
| How jobs are scored, or the minimum score | **change my job scoring** |
| Job titles, salary, location, commute, office days, exclusions | **update my search preferences** |
| How many jobs each search shortlists | **update my search preferences** |
| Which job sites are searched | **change my job sites** |
| How the CV and cover letter look | **change my CV layout** |
| A fact or achievement in your career record | **update my CV history: ...** |
| Where results are emailed | **change my results email** |
| How new chats are named | **change my chat names** |
| How often you're offered a job log review, when follow-ups are suggested, and whether Claude checks your emails | **change my job log review** |

## Keeping your usage down

Each search reads your preferences, career record, job sites and adverts, and everything earlier in a chat is re-read every time you send a message. So:

- **Start a new chat for each job search**, and another for each tailored CV. Nothing is lost: your job log keeps track, so a new chat can still find "job 2 from my last search", and you can always reopen an old chat to ask about its jobs.
- Ask for the **cover letter in the same chat**, straight after its tailored CV. It reuses the work already done.
- Run **setup in its own chat**.
- For small changes (minimum salary, commute, shortlist size), **edit your Preferences document directly** rather than running setup.
- **Desktop-app sites cost more to search** than Indeed or Reed. Switch off any that rarely find you anything.
- A smaller **Shortlist size** and **Search cap** make each search cheaper.
- **PDF copies** and **saving to Drive** each add a little to every tailored CV. Turn off what you don't need.
- A **job log review** with email checks adds a little to the search it follows. Skip it when you're short of allowance.

New chats are named for you (you choose the names in setup, or say **change my chat names**). Only new chats are named: a chat you were already using keeps its name.

## Your current CV

Your career record marks everything on your **current CV**: the profile, skills, qualifications, every role and every bullet, word for word and in order. Different wordings of the same achievement from older CVs are kept beneath, and things only on older CVs are kept too, unmarked.

- Tailored CVs and cover letters use **only your current CV**. Older material is suggested under "Worth considering", and only added if you say so.
- When you have a new CV, say **add my new CV**. Anything no longer on it stays in your history but stops being used.
- Upgrading from an earlier version of this kit: the first time you use it, Claude asks for your latest CV and marks it before doing anything else.

## How jobs are scored

Every job gets a score out of 100, in four parts: **experience fit** (40 points: how much of what the advert asks for your career record shows, with recent experience and must-haves counting most), **job title** (25), **location and working pattern** (20) and **level and pay** (15). Only jobs scoring **70 or more** are shortlisted. As a guide, 85+ means you've done this job before, 70 to 84 is a credible application and 55 to 69 would be a stretch.

Two safeguards apply:
- **Something essential is missing**, such as a named qualification: the job can't score more than 60.
- **Not enough matching experience**: a job also needs a fair share of the experience points (24 of 40 at the usual minimum score of 70), so a good title and location can't make up for weak experience. The share falls if you lower your minimum score.

If more jobs pass than fit your shortlist, the email mentions the best of the rest, and they can come up again in your next search.

Your email and job log show how each job's score was made up, so you can see what to adjust. Say **change my job scoring** to pick a ready-made weighting (Balanced, Experience first, Location matters most, Career step up), set your own, or change the minimum score.

## ATS-friendly CVs

Many employers use an applicant tracking system (ATS): software that reads your CV as plain text and matches it against the advert's key words, before a person sees it.

- **During setup**, Claude checks your CV layout for things these systems often misread: contact details in the page header, tables, columns, text boxes, icons and unusual headings. If it finds any, you choose either an **ATS-safe version** of your layout (same fonts and look, with the content moved where these systems can read it) or to **keep your layout exactly**. You can switch at any time by saying **change my CV layout**.
- **For every tailored CV**, Claude makes sure the advert's key terms that are on your current CV stay visible, and writes well-known acronyms in full the first time (for example "financial planning and analysis (FP&A)").
- **You're told the result**, for example "ATS: 9 of 11 key terms covered. Missing: IFRS 16, Workday." Missing terms that aren't in your record are **never added**: they're listed so you can add them with **update my CV history** if you really have that experience.

## Job sites

No sites are switched on until you choose them in setup. Claude suggests the ones that suit your field and tells you what each is best for.

| Works in any Claude app | Needs the Claude desktop app | Specialist (offered if they suit your field) |
| --- | --- | --- |
| Indeed, Reed, Work Hub (gov.uk), ZipRecruiter | Totaljobs, CV-Library, LinkedIn, Adzuna, Arbeitnow | eFinancialCareers, CWJobs, Caterer.com, NHS Jobs, jobs.ac.uk, CharityJob, TES |

- **Add any other site**: run job-search-setup, choose Job sites, and name it. Claude works out the best way to reach it and tests it with a real search before adding it.
- **Desktop-app sites**: run your job searches from the Claude desktop app, with it open and online.
- **Signing in**: all the listed sites work without signing in. If one ever asks for a sign-in, Claude will offer to let you sign in yourself in its built-in browser. It never sees your password. Some sites (LinkedIn especially) don't allow automated tools in their terms, so Claude will warn you first and you decide.
- **Not supported**: sites that need a private "API key", and sites that demand a "prove you're human" check for every search (such as Civil Service Jobs, which you'll need to check by hand).

## Your documents

- Tailored CVs and cover letters are **Word documents**, sent to you in the Claude chat and saved in **Job Search (Claude) › Applications** in a folder for each job, with an email linking to them.
- **Want PDFs?** Open a document in Word or Google Docs and save or download it as PDF. Or set "Create PDF copies" to Yes in your Preferences.
- **Want a shorter CV?** Ask, for example "tailor my CV for job 2 and keep it to 2 pages".
- **Don't need them in Drive?** Set "Save files to Google Drive" to No and they'll only be sent in the chat.
- Always read each CV and cover letter before you send it.

## Changing your preferences

Open **Job Search (Claude) › Preferences** in Google Drive and edit the text after each colon. Each setting has a short help line above it, and your next search uses the changes. If you make a slip, Claude either fixes it for that run and tells you, or tells you exactly which line to correct.

## Your job log

**Job Search (Claude) › Job Search Log** has three tabs:
- **Shortlisted**: every job you were sent, with its source, score, apply link and any tailored documents you asked for. The **Status** column (Applied, Interviewing, Rejected, Offer, Not interested) records where each one stands, with the date it changed. Say **I've applied for job 2** (or got an interview, rejected, offer, not interested) and Claude updates it for you, or type it in yourself. Jobs with a status are never shown again.
- **Reviewed**: jobs that were checked but not shortlisted, with the reason.
- **Runs**: one line per search, showing which sites were used and how many jobs each found.

**Reviewing your job log.** Once a week (you can change how often in your Preferences, or say **change my job log review**), Claude offers at the end of a search to go through your open jobs: the ones with no status yet, and those you've applied for or are interviewing for. You reply in one line, for example "1 applied, 3 rejected". If you agree, Claude also checks your Gmail for replies from those employers and suggests an update for each. It never replies to them or opens links, and nothing changes until you say so. If you applied 21 or more days ago and there's no reply (you can change this too), Claude offers to write a short follow-up for you to send, keep waiting, or mark the job Rejected. You can skip the review, and you'll be asked again after your next search. Say **review my job log** to do one at any time.

## Privacy

- The plugin contains no personal data. Your CVs, preferences and job log live only in your own Google Drive.
- If you share this plugin with friends, none of your information goes with it.
- Don't share your **Job Search (Claude)** folder.
- Claude only reads your emails if you allow it during a job log review, and only to look for replies from employers in your log. Nothing from your emails is saved. Change this with **change my job log review**.

## Troubleshooting

| Problem | What to do |
| --- | --- |
| "I can't find your Job Search (Claude) folder" | It's been renamed, binned or deleted. Rename it back, restore it, or run job-search-setup. |
| "You don't have any job sources switched on" | Run job-search-setup and choose Job sites. |
| No email arrived | Check spam, then the "Recipient email" line in your Preferences. |
| "Your job log wasn't updated" | Your Google Sheets connection may have expired. Reconnect it in Claude's settings under Connectors. |
| A site "wasn't searched" | The email says why and what to do: usually reconnect it, run from the desktop app, or try again next time. |
| Too few jobs | Check the "ruled out by your preferences" line in your results email to see which setting removes most. Lower "Score threshold" (this also lowers the experience a job needs), widen "Maximum commute", add search keywords, or add another site. |
| Jobs aren't a good fit | Raise "Score threshold", tighten "Target job titles", and check your CV History has your recent achievements. |
| "I need your latest CV" | Your career record doesn't mark your current CV yet (records from before version 0.5). Attach your latest CV and Claude will mark it. |
| A tailored CV is longer than mine | Claude flags it and shortens the reworded bullets. Ask for "keep it to [n] pages" if you want it shorter still. |
| Searches feel slow | Fewer desktop-app sites and a smaller "Shortlist size" both speed things up. |
| Using up your Claude allowance quickly | Start a new chat for each search and each tailored CV. See "Keeping your usage down". |
| A chat wasn't named | Only chats that start with a search or tailored CV are named, and only in Claude apps that allow it. Check the "Chat name" lines in your Preferences. |
| Upgrading from version 0.1 | Run job-search-setup once: choose Job sites to pick your sites again, and CV layout to refresh your template. Your career record, preferences and log carry over. |

## What's inside (for the curious)

Six skills (**job-search-setup**, **job-search**, **cv-data**, **cv-formatter**, **cover-letter-generator**, **job-tracker**), shared guidance files, a catalogue of tested job sites, blank templates, and small helper scripts that copy your CV layout exactly, check it for application systems, and check every document.
