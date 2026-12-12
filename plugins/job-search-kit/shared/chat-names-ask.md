# Asking for chat names (Preferences without them)

Read this only when the Preferences doc has **neither** chat-name line, or when setup asks for chat names ("Choose my own" below). The settings themselves are in `chat-names.md`.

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
