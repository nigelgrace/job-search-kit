# Job Search Kit for Claude

A Claude plugin for job seekers. Say **run job search** and Claude searches the job sites you choose, shortlists only strong matches, logs every job in a Google Sheet and emails you a summary. For any job you like, it tailors your CV and writes a cover letter in your own CV's layout, using only facts from your career record. **It never makes anything up.** Tell it when you've applied, had an interview or got an offer, and it keeps your log up to date.

All your personal data stays in your own Google Drive. This repository contains no personal data.

## Install

You need a Claude plan that allows plugins (Pro, Max, Team or Enterprise) and a Google account (Gmail, Google Drive, Google Sheets and Google Docs, each connected to Claude).

1. In Claude, open **Customize**, then **Plugins**.
2. Click **Add**, then **Add marketplace**, and enter `nigelgrace/job-search-kit`.
3. Find **job-search-kit** in that marketplace and install it.
4. In a new chat, type **run job-search-setup** and follow the steps (about 15 to 20 minutes).

New versions arrive through the marketplace: use **Check for updates**, or turn on **Sync automatically**. After an update, Claude may show a notice that executable files or settings may have changed. That's normal after any update and nothing needs doing.

**Using Claude Code?** Run `/plugin install job-search-kit --marketplace nigelgrace/job-search-kit`.

## More information

The full guide, covering setup, everyday use, scoring, ATS checks, job sites, privacy and troubleshooting, is in [plugins/job-search-kit/README.md](plugins/job-search-kit/README.md). It's also shown on the plugin's page in Claude's settings.

## Licence

MIT: free to use, share and adapt. See [LICENSE](LICENSE).
