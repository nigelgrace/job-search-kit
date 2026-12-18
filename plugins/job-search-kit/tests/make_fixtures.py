"""Build small sample files for the tests (no personal data)."""
import re

import docx
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.shared import Pt, Cm


def make_cv_template(path):
    """A simple, ATS-friendly CV. Returns {role name: element index} for the map."""
    d = docx.Document()
    sec = d.sections[0]
    sec.left_margin = sec.right_margin = Cm(2)
    idx = {}

    def para(key, text, style=None, bold=False, size=None):
        p = d.add_paragraph(style=style)
        r = p.add_run(text)
        r.bold = bold
        if size:
            r.font.size = Pt(size)
        if key:
            idx[key] = len(d.element.body) - 2   # last element is sectPr
        return p

    para("name", "Jane Template", bold=True, size=18)
    para("contact", "Town | 01234 567890 | jane@example.com")
    para("spacer", "")
    para("section_heading", "PROFILE", bold=True, size=12)
    para("profile_text", "Profile text goes here.")
    para("skills_line", "Skill one | Skill two")
    p = d.add_paragraph()
    p.paragraph_format.tab_stops.add_tab_stop(Cm(17), WD_TAB_ALIGNMENT.RIGHT)
    r = p.add_run("Job Title"); r.bold = True
    p.add_run(", Company, Town")
    p.add_run("\t")
    r = p.add_run("2020 – Present"); r.italic = True
    idx["role_header"] = len(d.element.body) - 2
    para("bullet", "Achievement bullet.", style="List Bullet")
    para("body", "Plain body line.")
    d.save(path)
    return idx


def cv_map(idx):
    P = idx
    return {
        "version": 3, "ats_mode": "exact", "ats_checked": "2026-12-12", "ats_issues": [],
        "prototypes": {"name": P["name"], "contact": P["contact"], "section_heading": P["section_heading"],
                       "profile_text": P["profile_text"], "skills_line": P["skills_line"],
                       "role_header": P["role_header"], "role_subline": None, "bullet": P["bullet"],
                       "earlier_career_line": P["body"], "qualification_line": P["body"],
                       "education_line": P["body"], "other_line": P["body"], "body": P["body"],
                       "spacer": P["spacer"]},
        "section_order": ["profile", "skills", "experience", "earlier", "qualifications", "education", "other"],
        "section_names": {"profile": "PROFILE", "skills": "KEY SKILLS", "experience": "CAREER HISTORY",
                          "earlier": "EARLIER CAREER", "qualifications": "QUALIFICATIONS",
                          "education": "EDUCATION", "other": "ADDITIONAL INFORMATION"},
        "date_format": "Mon YYYY", "date_separator": " – ", "present_word": "Present", "years_separator": "–",
        "layout": {
            "header": [{"proto": "name", "segments": ["{full_name}"]},
                       {"proto": "contact", "segments": ["{location} | {phone} | {email} | {linkedin}"]}],
            "heading": [{"proto": "spacer", "keep": True},
                        {"proto": "section_heading", "segments": ["{heading}"]}],
            "profile": [{"proto": "profile_text", "segments": ["{text}"]}],
            "skills": {"mode": "line", "proto": "skills_line", "separator": " | "},
            "role": [{"proto": "role_header", "segments": ["{title}", ", {company}, {location}", "{dates}"]}],
            "bullet": [{"proto": "bullet", "segments": ["{text}"]}],
            "after_role": [],
            "earlier": [{"proto": "earlier_career_line", "segments": ["{title}, {company} ({years})"]}],
            "qualification": [{"proto": "qualification_line", "segments": ["{text}"]}],
            "education": [{"proto": "education_line", "segments": ["{text}"]}],
            "other": [{"proto": "other_line", "segments": ["{text}"]}],
            "footer": []},
        "style_summary": "Test layout."}


def letter_map(idx):
    return {"version": 3,
            "prototypes": {"name": idx["name"], "contact": idx["contact"], "body": idx["body"],
                           "bullet": idx["bullet"], "spacer": idx["spacer"]},
            "layout": {"gap": [{"proto": "body", "segments": [""]}],
                       "gap_after": ["header", "date", "recipient", "greeting", "closing"],
                       "gap_between_paragraphs": False, "signature_gaps": 2}}


def make_escaped_history(source, path):
    """A copy of a CV History text file as Drive's read tool returns it (Markdown backslashes),
    with the byte order mark and CRLF line endings of a Windows text file."""
    with open(source, encoding="utf-8") as fh:
        text = re.sub(r"([=&\[\]_])", r"\\\1", fh.read())
    with open(path, "w", encoding="utf-8-sig", newline="\r\n") as fh:
        fh.write(text)


def make_unfriendly_cv(path):
    """A CV with things ATS systems misread: contact details in the page header,
    a two-column layout table and an icon font."""
    d = docx.Document()
    d.sections[0].header.paragraphs[0].text = "jane@example.com | 01234 567890"
    d.add_paragraph().add_run("Jane Template").bold = True
    t = d.add_table(rows=1, cols=2)
    t.cell(0, 0).text = "Finance Manager, Acme Ltd"
    t.cell(0, 1).text = "2020 – Present"
    p = d.add_paragraph()
    r = p.add_run("")
    r.font.name = "Wingdings"
    p.add_run(" Cut costs by 10%.")
    d.add_paragraph("EXPERIENS")
    d.save(path)
