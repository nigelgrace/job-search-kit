# Choosing, adding, testing and managing job sources (setup only)

No source is switched on until the user chooses it here. Read `source-catalogue.md` first.

At **every** question in this section, the user can also choose **Go back** or **Cancel**. When adding a site, also offer **Try a different access method**. Use tappable choices where available.

## 1. Offer the tailored lists

Use the confirmed `Sectors and role types` from Preferences and the sector table in the catalogue. Leave out sources that don't suit the user. Give each source one line: name, what it's best for, and anything they should know (for example "salary usually missing").

Ask in up to three questions (multi-select, up to 4 options each; split a longer list across two questions):

1. **"Recommended: these work in any Claude app."** Pre-select nothing, but mark the best two for the user's sector as recommended (normally Indeed and Reed).
2. **"Also available: these need the Claude desktop app."** Say first: "These are searched through Claude's built-in browser, so they only work when you run job-search from the Claude desktop app. They also make searches a little slower." If the built-in browser isn't available in this session, say they can be added later from the desktop app and skip the question.
3. **"Specialist sites for your field."** Catalogue specialist sources for the user's sectors. If the catalogue has none for their field, web search for 2 or 3 well-known specialist job boards in the user's country and offer them labelled "not pre-tested". For public-sector users, mention that Civil Service Jobs has to be checked by hand.

Then ask: "Is there any other job site you'd like to add?" (step 3).

Show the LinkedIn or Adzuna terms note from the catalogue when either is chosen, and let the user change their mind.

## 2. Test, then add

For each chosen source, run **one real search** with the user's main keyword and home town, reading results as `sources-run.md` describes.

- Show up to 5 results in chat (title, company, location, salary, posted date).
- **Check the filters**: do the results match the keyword and the place? Record `Filters work: Yes`, `Keyword only`, `Loose` or `No`. If not `Yes`, tell the user: "This site doesn't filter well, so I'll filter its results myself. Expect fewer matches from it."
- **Check the fields**: note any of title, company, location, salary, posted date or link that are missing, and what that means (for example "no posting dates, so the age limit can't be applied").
- For browser sources, confirm the card selector returns jobs. If it doesn't, try the link fallback, then save whichever works.
- **Passed** (real, relevant jobs came back): back up the Preferences doc once per setup session, then add the block below.
- **Failed**: don't add it. Say what happened in one line and offer: try a different access method, skip this source, or go back to the list.

Batch the testing where possible: test all chosen sources, then report once.

```
Source: [Name]
Type: connector | public api | web fetch | browser
Enabled: Yes
How to search: [tool and parameters, or the address pattern with {kw} and {town}]
How to read results: [filter prompt | selector and link pattern]
Filters work: Yes | Keyword only | Loose | No
Fields available: [list, noting gaps]
Best for: [sectors and levels]
First page only: Yes | No
Login needed: No | Optional | Yes
Signed in: No
Last tested: YYYY-MM-DD (passed, n results)
Notes: [terms note or other remarks]
```

## 3. Add another site

Ask for the site's name or address. Try access methods **in this order** and stop at the first that returns real, correctly filtered jobs. Tell the user which method you're trying in a few words.

1. **Connector.** Search the connector registry for the site name. If one exists, show the connect card and guide the user (see `connector-check.md`), then read its tool descriptions for the search parameters.
2. **Free public API.** Web search "[site] jobs API". Use it only if it needs no key and no account and its search filters work. If it needs a key or account, say: "This site's data feed needs a private key, which Claude can't use safely, so I'll try another way." Then move on.
3. **Web fetch.** Find the site's search results address (run a search on the site's form with web fetch or web search for the pattern) and fetch a results page with the filter prompt.
4. **Browser session.** Always Claude's built-in browser. If it isn't available, explain that this needs the Claude desktop app and offer to stop here. Otherwise open the site's search results page, work out the address pattern and card selector, and test.

**If the site needs a sign-in** (method 4, or results only appear signed in): explain it, give the warning from "Sign in to a source", and continue only if the user agrees.

**Stop and don't add** if the site demands a CAPTCHA for every search, or nothing returns real jobs. Say so plainly and suggest checking that site by hand.

Then test and add as in step 2.

## 4. Sign in to a source

Used when the user asks, when a site only works signed in, or after a run reported code B or F.

1. Give the warning first and wait for a clear yes: "Signing in means Claude searches [Source] using your own account. [LinkedIn: LinkedIn's terms don't allow automated tools, and there's a small risk your account could be restricted. | Others: Its terms may restrict automated tools; check them if you're unsure.] Do you want to go ahead?" Choices: Yes, sign in / No, keep it signed out / Remove this source.
2. Open the site's sign-in page in the built-in browser. Check the browser pane is showing (follow the `built-in-browser` skill; if it's hidden, tell the user how to bring it back). Say: "[Source] is open in Claude's browser. Please sign in there yourself. I never see or type your password. Type **done** when you're in, or **cancel**."
3. Run a test search. If results appear, update the block: `Login needed`, `Signed in: Yes (since YYYY-MM-DD; warning accepted)`, `Last tested`.
4. If it still shows a sign-in page, say so and offer to try again or cancel.

## 5. Manage sources

Offer: **Add from the list**, **Add another site**, **Test** (one or all; update `Last tested`), **Switch off or on** (change `Enabled`), **Sign in to a source**, **Remove** (confirm first; warn if no enabled source would remain).

Edit single lines with a replace edit matching the whole line. Back up the Preferences doc before removing a block.

## 6. After choosing

- If any browser source is enabled, tell the user: "Run job searches from the Claude desktop app, with it open and online, so these sites can be searched. Your search limit rises automatically to allow for them."
- If only one source is enabled, suggest adding a second for coverage.
