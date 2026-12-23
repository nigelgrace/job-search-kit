# When a job source fails

Read this only when a source fails during a run, or has an old block (last section). `sources-run.md` says how to carry on.

## Codes and messages

| Code | Situation | Message |
| --- | --- | --- |
| A | Built-in browser not available (run started from the web or mobile app, or the desktop app is closed or offline) | "**[Source]** wasn't searched because it needs Claude's built-in browser, which only works when you run job-search from the Claude desktop app with the app open and online. Either run job-search from the desktop app in future, or remove this source by running job-search-setup and choosing Job sites." |
| B | A source marked `Signed in: Yes` shows a sign-in page (sign-in expired) | "**[Source]** wasn't searched because your sign-in there has expired. To sign in again, run job-search-setup, choose Job sites, then Sign in to [Source]." |
| C | CAPTCHA or "unusual traffic" block | "**[Source]** blocked the search with a 'prove you're human' check, which I'm not able to complete. It'll be tried again next run. If it keeps happening, consider removing it." |
| D | Connector disconnected, erroring or access declined | "**[Source]** didn't respond (your connection to it may have expired). Reconnect it in Claude's settings under Connectors, then run job-search-setup, choose Job sites, then Test." |
| E | No readable jobs, or the page layout changed | "**[Source]** returned no readable jobs this time. The site may have changed. Run job-search-setup, choose Job sites, then Test, to check it." |
| F | A signed-out source now asks for sign-in | "**[Source]** asked you to sign in this time, so it wasn't searched." Then the sign-in offer below. |
| G | Page error or temporary fault (such as an HTTP 500) | "**[Source]** had a temporary problem. It'll be tried again next run." |

If a better access method now exists for a failed source (for example a connector for a site used through the browser), add: "A better way to reach this site may be [method]. Run job-search-setup and choose Job sites to switch."

### Sign-in offer (code F, and code B)

In the email and in the end-of-run chat message, offer once per source:

"Would you like to sign in to [Source] so it works on the next run? **Before you decide:** signing in means Claude searches using your own account. [Site-specific line.] Only do this if you're comfortable with that. To go ahead, reply **sign in to [Source]** or run job-search-setup and choose Job sites."

Site-specific lines: LinkedIn: "LinkedIn's terms don't allow automated tools, and there's a small risk your account could be restricted." Adzuna and others: "[Source]'s terms may restrict automated tools; check them if you're unsure."

If the user replies yes in chat after the run, follow "Sign in to a source" in `sources-setup.md`.

## Old blocks from version 0.1

A block for Arbeitnow whose `How to search` mentions `api/job-board-api` must not be used (it returns a huge unfiltered list). Skip it and add to the email: "Arbeitnow needs switching to its new access method. Run job-search-setup and choose Job sites."
