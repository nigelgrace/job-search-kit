# The user's Drive workspace

All personal data lives in the user's own Google Drive. The plugin holds none, and nothing personal is ever written into plugin files.

## Folder and files

Top-level folder in My Drive: **`Job Search (Claude)`**

| File (exact title) | Type | Purpose |
| --- | --- | --- |
| `Preferences` | Google Doc | Search criteria, settings, recipient email and job sources. The user edits it directly. See `preferences-format.md`. |
| `CV History` | Google Doc | The master career record. See `cv-history-format.md`. |
| `CV Template.docx` | Word file (not converted) | The user's own CV layout. |
| `CV Template Map.json` | Text file (not converted) | How the template's parts are used. |
| `Cover Letter Template.docx` | Word file (not converted) | A copy of the CV template, used for letters. |
| `Cover Letter Template Map.json` | Text file (not converted) | Map for letters. |
| `Job Search Log` | Google Sheet | Tabs `Shortlisted`, `Reviewed`, `Runs`. See `log-sheet.md`. |
| `Applications` | Folder | One subfolder per job that gets a tailored CV or cover letter: `YYYY-MM-DD [Company] - [Job title]`. Searches don't create folders. |
| `Backups` | Folder | Dated copies made before setup changes anything. |

## Finding it (start of every skill)

1. Search Drive: `title = 'Job Search (Claude)' and mimeType = 'application/vnd.google-apps.folder' and trashed = false`.
2. **None**: stop. "I can't find your Job Search (Claude) folder in Google Drive. It may have been renamed, moved to the bin or deleted. If you renamed it, change the name back. Otherwise run **job-search-setup** to create it." (In setup, none simply means first-time setup.)
3. **More than one**: ask which to use, showing each one's last-changed date and link. Never guess.
4. **One**: list its contents once (`parentId = '<folder id>'`) and match files by title, ignoring case and spacing. If a file this skill needs is missing, name it and point to the matching section of **job-search-setup**. Don't recreate files silently.

Keep the file IDs for the rest of the session. Don't search again.

## Reading

- Google Docs: the Drive **download** tool, exported as `text/plain` (`download_file_content`, `exportMimeType: text/plain`; search "google drive download" if the name differs). Save the result to a file and read that file. Never use the Drive read tool for `CV History` or `Preferences`: its Markdown output puts backslashes in front of characters such as `=`, `&` and `[`. Find settings by their labels, not by position.
- Word and JSON files: the Drive download tool, decoded into the work folder. Download each file once per session.
- Sheet: the Sheets get-values tool, asking only for the columns needed.

## Writing

- **New Google Doc**: create with text content and `text/plain`, in the folder. Drive converts it.
- **Word, PDF, JSON**: create with base64 content, the right MIME type and conversion **disabled**. Uploading costs a lot, so upload each file once and only when needed (`building-documents.md`, "Delivering the files").
- **Copying a file** (for example the letter template from the CV template): use the Drive copy tool. It costs nothing.
- **One setting or line in a Doc**: a replace-all-text edit matching the whole existing line exactly as it appears in the plain-text download. The read tool's escaped version won't match lines containing `&` or `[`.
- **Large change to a Doc**: build the new text from the plain-text download, never from the read tool's output. Before uploading, check it contains no `\=`, `\&`, `\[` or `\]`, and remove any backslashes like these first, or they're saved into the Doc for good. Then back the Doc up, create the new version with the same title, and move the old one to `Backups` renamed `[Title] (backup YYYY-MM-DD HHMM)`. Never leave two files with the same title in the main folder.
- Nothing is ever deleted: old files go to `Backups`.

## Backups (setup and cv-data only)

Before changing `Preferences`, `CV History` or a template, copy the current file into `Backups` as `[Title] (backup YYYY-MM-DD HHMM)`. Once per file per session is enough. Tell the user in passing.

## Privacy note (say once, at the end of setup)

"Everything personal (your CV, preferences and job log) is in your own Google Drive, in the Job Search (Claude) folder. If you share this plugin with friends, none of your data goes with it. Don't share the folder itself."
