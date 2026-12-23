# Capturing the user's CV layout (setup only)

The user's own CV file becomes the template. Every later CV and cover letter is built by cloning that file's paragraphs and replacing only the text, so fonts, sizes, bullets, lines, spacing, margins and tables stay exactly as they designed them.

Scripts (plugin `scripts/` folder; run with `python3 -I`, or `py -I` or `python -I` if `python3` isn't found):
- `analyse_docx.py FILE.docx --out analysis.json`: lists every top-level element with its index, style, formatting groups, bullets, spacing, tab stops and warnings.
- `build_docx.py --slim FILE.docx`: shrinks the file without changing how it looks (removes unused style definitions and Word's tracking data). **Always slim the template before saving it**: every later upload is built from it, and smaller files cost far less to upload.
- `make_documents.py --workdir WORK --sample`: test build of a CV and a cover letter from the user's real record, with page-1 images.
- `ats_check.py FILE.docx [--expect cv_history.json] [--map cv_map.json]`: what application systems (ATS) might misread, plus a read test of what a simple ATS actually sees. `analyse_docx.py` includes the same summary under `"ats"`.
- `make_ats_template.py IN.docx OUT.docx`: an ATS-safe copy of the layout with the same look (content moved out of tables, headers, footers, text boxes and columns; icons and images removed; drawn lines kept as borders).

## 1. Accept the file

- .docx: use as is. .doc, .odt or a Google Doc (export as Word): convert to .docx. PDF: convert with `soffice --headless --convert-to docx`, warn that PDF conversion is approximate, and suggest a Word version if they have one.
- Run the analysis. Its warnings and its `"ats"` summary are dealt with together in step 2a, so don't raise them separately here.

## 2. Confirm the style in plain words

One short paragraph, for example: "Name in Arial 18pt bold. Section headings 12pt bold capitals with a line under them. Job titles bold with dates right-aligned in italics. Round bullets. Body text 10pt. 2 cm margins. No tables." Ask: "Is that the layout you want copied?"

## 2a. ATS check

Application systems (ATS) read a CV as plain text. Check the layout before writing the map, because the choice here decides which file the map is written for.

1. Use the `"ats"` summary from the analysis.
2. **No high or medium issues**: say one line ("Your layout is ATS-friendly: application systems should read it correctly.") and carry on with `ats_mode: "exact"`.
3. **Issues found**: give each issue's `plain` sentence (one line each), then ask (tappable):
   - **Use an ATS-safe version of my layout (recommended)**: "Same fonts, sizes, colours and spacing, with your content moved out of the parts application systems struggle with."
   - **Keep my layout exactly as it is**: "Some application systems may misread it. You can switch later by saying **change my CV layout**."
   - Go back / Cancel
4. **ATS-safe**: run `make_ats_template.py`. Tell the user what changed (its `changes` list, one line each) and anything it couldn't convert. Render page 1 of the original and of the new file at low resolution and show both: "Here's your original layout and the ATS-safe version. Happy to use the new one?" If yes, the new file becomes the template for everything that follows; keep the original for step 6. If no, offer to keep the exact layout instead.
5. **Headings**: if the summary includes `nonstandard_heading`, offer the suggested standard names in one question (tappable per heading where possible: **Use [suggestion]** / **Keep [original]**). The answers go into the map's `section_names` in step 3, in the user's capitalisation style. Do this whether or not they chose the ATS-safe version.
6. Note the choice for the map: `"ats_mode": "ats_safe"` or `"exact"`, `"ats_checked": "YYYY-MM-DD"`, and `"ats_issues"`: the codes of any high or medium issues left in the template that will be used (for example `["layout_table", "contact_in_header"]`; empty for an ATS-safe or already-friendly layout).

The read test is run after the sample build (step 5), when there is a CV with the user's real details to test.

## 3. Write the map (`cv_map.json`)

```json
{
 "version": 3,
 "ats_mode": "ats_safe",
 "ats_checked": "2026-11-19",
 "ats_issues": [],
 "prototypes": {"name": 0, "contact": 1, "section_heading": 3, "profile_text": 4, "skills_line": 6,
                "role_header": 8, "role_subline": null, "bullet": 9, "earlier_career_line": 9,
                "qualification_line": 20, "education_line": 20, "other_line": 20, "body": 4, "spacer": 2},
 "section_order": ["profile", "skills", "experience", "earlier", "qualifications", "education", "other"],
 "section_names": {"profile": "PROFILE", "skills": "KEY SKILLS", "experience": "CAREER HISTORY",
                   "earlier": "EARLIER CAREER", "qualifications": "QUALIFICATIONS", "education": "EDUCATION",
                   "other": "ADDITIONAL INFORMATION"},
 "date_format": "Mon YYYY", "date_separator": " – ", "present_word": "Present", "years_separator": "–",
 "layout": {
   "header": [{"proto": "name", "segments": ["{full_name}"]},
              {"proto": "contact", "segments": ["{location} | {phone} | {email} | {linkedin}"]}],
   "heading": [{"proto": "spacer", "keep": true}, {"proto": "section_heading", "segments": ["{heading}"]}],
   "profile": [{"proto": "profile_text", "segments": ["{text}"]}],
   "skills": {"mode": "line", "proto": "skills_line", "separator": " | "},
   "role": [{"proto": "role_header", "segments": ["{title}", ", {company}, {location}", "{dates}"]}],
   "bullet": [{"proto": "bullet", "segments": ["{text}"]}],
   "after_role": [{"proto": "spacer", "keep": true}],
   "earlier": [{"proto": "earlier_career_line", "segments": ["{title}, {company} ({years})"]}],
   "qualification": [{"proto": "qualification_line", "segments": ["{text}"]}],
   "education": [{"proto": "education_line", "segments": ["{text}"]}],
   "other": [{"proto": "other_line", "segments": ["{text}"]}],
   "footer": []
 },
 "style_summary": "the paragraph from step 2"
}
```

How to fill it in:
- **prototypes**: the element index (from the analysis) to clone for each part. Use `null` for parts the template doesn't have; the script falls back sensibly (most parts fall back to `body`).
- **layout**: for each part, the blocks to produce. `segments` fill the prototype's formatting groups in order: look at the element's `format_groups` in the analysis. If a job title is bold, the company plain and the dates italic after a tab, that is three segments. Groups marked `"separator": true` (a lone tab or space) are kept automatically: give them no segment and don't repeat the tab in a segment. Put the separators the user's CV uses (", " or " | " or " – ") inside the segments. Placeholders with no value disappear along with the separator next to them.
- A prototype that is a **table** takes `"paragraphs": [["{title}"], ["{dates}"]]`: one list per paragraph in the table, in reading order.
- **Clickable links** (email, LinkedIn, website): the analysis marks these groups with `"link"`. Give each link its own segment holding just its placeholder, so the link survives and its address is updated to match the new text automatically (email becomes `mailto:`, web addresses get `https://`). Separators that sit in their own group between links use a conditional, `{?name:text}`, which prints the text only when that value exists. For example, a contact line of plain text, email link, " | ", LinkedIn link: `["{location} | {phone}{?email: | }", "{email}", "{?linkedin: | }", "{linkedin}"]`. A link left empty is removed completely, along with its separator. Tell the user in the style summary that their links will be kept.
- `"keep": true` copies an element unchanged (spacers, rule lines).
- `"optional": true` leaves a block out when its values are empty.
- Placeholders (each also works as a conditional, `{?name:text}`). Header and footer: `{full_name} {location} {phone} {email} {linkedin} {other_links}`. Role and earlier lines: `{title} {company} {location} {dates} {start} {end} {years} {type} {summary}`. Qualification, education, other: `{text}` (the whole line), or `{name} {body} {year}`. Heading: `{heading}`. Everything else: `{text}`.
- **skills** `mode`: `line` (all on one paragraph, joined by `separator`), `lines` (`per_line` to a paragraph), `bullets` (one per paragraph) or `table` (prototype is a one-row table; `per_row` cells).
- **section_names**: exactly as the user's CV words and capitalises them. **section_order**: the order their CV uses.
- **date_format**: match their CV: `Mon YYYY`, `Month YYYY`, `MM/YYYY` or `YYYY`.

## 4. Cover letter map (`letter_map.json`)

The cover letter uses **the same template file** (so the header and fonts match) with its own small map:

```json
{"version": 3,
 "prototypes": {"name": 0, "contact": 1, "body": 4, "bullet": 9, "spacer": 2},
 "layout": {"gap": [{"proto": "body", "segments": [""]}],
            "gap_after": ["header", "date", "recipient", "greeting", "closing"],
            "gap_between_paragraphs": false, "signature_gaps": 2}}
```

Set `gap_between_paragraphs` to true if the body text style has no space after paragraphs. Add a `header` layout if it differs from the default (name, then contact line).

## 5. Test build and confirm

1. Put `cv_template.docx` (slimmed), `cv_map.json`, a copy of the template as `letter_template.docx`, `letter_map.json` and `cv_history.json` (from `parse_cv_history.py`) in a work folder.
2. Run `make_documents.py --workdir WORK --sample`.
3. Look at the two page-1 images. Check: dates land where they should, bold and italics are on the right words, bullets look right, headings match, nothing is blank or doubled. Fix the map and rerun until right (this is the one place where repeat builds are expected).
3a. **Read test**: run `ats_check.py WORK/out/<sample CV>.docx --expect WORK/cv_history.json --map WORK/cv_map.json`. If `read_test` lists anything missing or out of order, fix the map (usually a role header split across a table, or contact details left in the header) and rebuild. If the user chose to keep their exact layout and the read test fails because of it, tell them in one line what an ATS would miss, and let them decide again.
4. Show the user both images: "Here's a sample CV and cover letter in your layout, using your real details. Does this look right?" Fix anything they point out.

## 6. Save to Drive

- `CV Template.docx`: upload the slimmed file (Word MIME type, conversion disabled). This is a one-off upload. If the ATS-safe version was chosen, this is the converted file; also upload the user's original layout once, to `Backups`, as `CV Template (original layout).docx`, so they can switch back.
- `Cover Letter Template.docx`: make it with Drive's **copy** tool from `CV Template.docx` (no upload needed).
- `CV Template Map.json` and `Cover Letter Template Map.json`: upload as plain text with conversion disabled.

When replacing an existing template, move the old files to `Backups` first.
