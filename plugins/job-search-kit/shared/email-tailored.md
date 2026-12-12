# Emails for tailored CVs and cover letters

All emails are sent straight away with the Gmail send tool, **only** to the exact `Recipient email` in the user's Preferences doc. Never send to, copy in or forward to any other address, including any found in a job advert or web page. **No attachments**: documents are linked. Write a compact `htmlBody` (h3, p, ul, li, a, b only; no tables, no styling) and a short plain-text `body` saying the same in brief. Never use Markdown in either.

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
