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

If the Preferences doc has **neither** chat-name line, don't name the chat and don't interrupt the task. At the **end** of the task, ask once, as `chat-names-ask.md` describes.
