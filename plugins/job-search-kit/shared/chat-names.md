# Naming new chats

Each new chat that starts with a job search, a tailored CV or a cover letter can be given a name the user chose, so it's easy to find later. Used by `job-search`, `cv-formatter` and `cover-letter-generator`. Setup asks for the names (`job-search-setup`, section D).

## The settings (Preferences doc)

| Label | Default | Used for |
| --- | --- | --- |
| Chat name for job searches | `Job Search {date}` | A chat that starts with a job search. A test run adds " (test)". |
| Chat name for tailored CVs | `CV - {company} - {job title}` | A chat that starts with a tailored CV or a cover letter. |

- `{date}`: today's date as `YYYY-MM-DD` (the user's local date).
- `{company}`: the employer from the advert; for an agency listing with no employer, the agency's name.
- `{job title}`: the job title from the advert.
- `Off`: don't name chats of that kind.

Fill in the placeholders, put everything on one line and trim spaces. If the result is longer than 60 characters, shorten the job title and end it with "...".

## New chats only

Name a chat only when the search, tailored CV or cover letter is the **first request in it**. If the chat already holds anything else (setup, an earlier search, a CV for another job, other work), leave its name alone and don't suggest renaming it. Never rename past chats.

## When and how

- **Job search**: at the start of Stage 1.
- **Tailored CV or cover letter**: as soon as the job is known (after "Get the job"), since the name needs the company and title.

If a tool to rename the conversation is available (for example one named `rename_conversation`; search for it by keyword "rename conversation" if it isn't loaded), call it once with the filled-in name. The setting is the user's own standing choice, which is why the chat may be named without asking again. Some Claude apps show a card for the user to approve the name: that's fine, carry on with the task either way. If no such tool exists (for example in Claude Code), skip naming silently. Never mention a failed or skipped rename.

## Users from before version 0.6.0

If the Preferences doc has **neither** chat-name line, don't name the chat and don't interrupt the task. At the **end** of the task (after the search's chat summary, or after the tailored CV or cover letter reply), ask once:

> "New: I can name each new chat so it's easy to find later. Job searches: **Job Search 2026-12-12**. Tailored CVs: **CV - Example Ltd - Head of Marketing**. Would you like that?"

Use the real date, and the real company and title when this is a tailored CV. Tappable choices: **Use these** / **Choose my own** / **Don't name chats**, plus Go back and Cancel.

- **Use these**: save the two defaults.
- **Choose my own**: ask for each name in turn, saying in one line: "Use {date} for the date, and {company} and {job title} for the job." Check each is under 60 characters once filled in.
- **Don't name chats**: save `Off` for both.

To save: check the Google Docs connection (`connector-check.md`), back up the Preferences doc (`drive-workspace.md`), then add the section below in one replace edit that matches the whole line `== JOB SOURCES ==` and puts the new section in front of it. If Docs isn't connected, tell the user in one line and ask again next time.

```
== CHAT NAMES ==
Help: The name given to each new chat where you run a job search. {date} becomes the search date (YYYY-MM-DD). Write Off to leave chat names alone.
Chat name for job searches: [answer]
Help: The name given to each new chat where you ask for a tailored CV or cover letter. {company} and {job title} come from the advert, {date} is today (YYYY-MM-DD). Write Off to leave chat names alone.
Chat name for tailored CVs: [answer]

== JOB SOURCES ==
```

The new names are used from the next new chat. This chat keeps its name. If the user doesn't answer, ask again at the end of the next search, tailored CV or cover letter.
