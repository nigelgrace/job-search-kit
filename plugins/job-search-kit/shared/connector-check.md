# Connection check (run before any other work)

Every skill starts here. Check only what the current skill needs, quietly, and say nothing if everything passes.

This plugin needs a Google account with four Claude connections: **Gmail**, **Google Drive**, **Google Sheets** and **Google Docs**. They're separate connections in Claude, so each is checked on its own. Without a Google account, say so plainly and stop.

| Connection | Needed by | Quick test (changes nothing) |
| --- | --- | --- |
| Google Drive | every skill | Search Drive for the folder `Job Search (Claude)`. Any answer, even none found, is a pass. |
| Google Sheets | job-search, job-search-setup, cv-formatter, cover-letter-generator, job-tracker | Its read-values tool loads (search "google sheets values"; name ends `get_values`). |
| Google Docs | job-search-setup, cv-data; other skills only when saving a new Preferences line (`chat-names-ask.md`, `status-review.md`) | Its edit tool loads (search "google docs update"; name ends `update_doc`). |
| Gmail | job-search, job-search-setup, standalone emailing; job log reviews read job-related emails only if the user allowed it (`status-review.md`) | The Gmail send tool loads (search "gmail send"; name ends `send_message`). Don't send anything as a test, except setup's test email. Load the read tools only for a review with email checks on. |
| Each enabled **connector** source (such as Indeed) | job-search; setup when adding it | Its search tool loads. |
| Built-in browser | only if an enabled source has Type `browser` | A built-in browser tool is present (`mcp__Claude_Browser__*` or `mcp__remote-devices__Claude_Browser__*`), or can be switched on with its enable tool. |

The first part of a tool's name varies between users, and may be an ID rather than the service's name. So search by keyword and match the end of the name, checking from its description that it belongs to the right service (more than one service can have a tool that sends messages or reads values). Useful searches: "gmail send", "google drive search", "google sheets values", "google sheets append", "google docs update", "indeed jobs". Try these before deciding a connection is missing.

## If Drive, Sheets, Docs or Gmail is missing

A skill can't run without the connections it needs (table above). Check them all together and, if several are missing, ask the user to connect them in one go. Help the user connect, then test again:

1. Search the connector registry for the service and show the result with the suggest-connectors tool, so the user gets a **Connect** button.
2. Say, in these words or close to them: "Click **Connect** on the card. A Google sign-in window opens: sign in and click **Allow**. This lets Claude create files in your Drive and send email from your Gmail only when you ask. Claude only reads your emails if you allow it later, to spot replies from employers. Then come back here and type **done**."
3. If no card can be shown: "Open Claude's settings, find **Connectors**, and connect **[name]**. Then come back and type **done**."
4. If it still fails after they say done, suggest disconnecting and reconnecting it.

## If a source's connector or the browser is missing

- **In setup**: help the user connect it the same way, or offer to skip that source.
- **In a job-search run**: don't stop. Treat that source as failed (`source-problems.md`, code D for a connector, code A for the browser) and carry on with the rest.

Never mention tool names, MCP or file paths to the user. Say "your Gmail connection", "your Google Sheets connection", "Claude's built-in browser".
