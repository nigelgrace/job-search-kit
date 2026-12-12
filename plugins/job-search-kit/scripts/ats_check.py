#!/usr/bin/env python3
"""Check a CV (.docx) for things applicant tracking systems (ATS) commonly misread.

Usage:
    python3 ats_check.py FILE.docx [--expect cv_history.json] [--map cv_map.json]

--expect  also run the read test against the user's career record: checks that their
          name, email, phone and every role's title, company and years can be read,
          in the right order, from the text a simple ATS would see.
--map     use the template map's section names for the headings check (more reliable
          than guessing which paragraphs are headings).

Prints JSON:
{
  "ats_friendly": true/false,              # false if any "high" or "medium" issue
  "issues": [{"code", "severity", "plain", "detail"}],
  "read_test": {"text_preview", "chars", "missing", "out_of_order"}   # missing/out_of_order only with --expect
}
Severity: high = content an ATS will probably lose or scramble; medium = may be misread;
note = worth knowing, rarely a problem.
"""
import argparse
import json
import re
import sys
import unicodedata

try:
    import docx
    from docx.oxml.ns import qn
except ImportError:
    sys.exit("python-docx is missing. Install it with: pip install python-docx --break-system-packages")

EMAIL_RE = re.compile(r"[\w.+'-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RE = re.compile(r"(?:\+?\d[\d ()-]{8,}\d)")
LINKEDIN_RE = re.compile(r"linkedin\.com/\S+|linkedin", re.I)
YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
SYMBOL_FONTS = {"symbol", "wingdings", "wingdings 2", "wingdings 3", "webdings", "marlett", "segoe mdl2 assets",
                "segoe ui symbol", "segoe ui emoji", "fontawesome", "font awesome", "material icons"}
COMMON_FONTS = {"arial", "aptos", "calibri", "cambria", "garamond", "georgia", "helvetica", "tahoma",
                "times new roman", "verdana", "arial narrow", "calibri light", "segoe ui", "book antiqua",
                "palatino linotype", "trebuchet ms", "century gothic", "lato", "open sans", "roboto"}
STANDARD_HEADINGS = {
    "profile": ["profile", "summary", "professional summary", "personal statement", "personal profile",
                "career summary", "about me", "executive summary", "career profile"],
    "skills": ["key skills", "skills", "core skills", "core competencies", "competencies", "areas of expertise",
               "technical skills", "key competencies", "skills and expertise"],
    "experience": ["experience", "career history", "work experience", "employment history", "professional experience",
                   "work history", "employment", "relevant experience"],
    "earlier": ["earlier career", "previous experience", "earlier experience", "early career", "prior experience"],
    "education": ["education", "education and training", "academic background"],
    "qualifications": ["qualifications", "certifications", "professional qualifications", "certificates",
                       "accreditations", "qualifications and certifications", "education and qualifications"],
    "other": ["additional information", "interests", "languages", "volunteering", "awards", "achievements",
              "key achievements", "references", "publications", "memberships", "other information"],
}
ALL_STANDARD = {h for names in STANDARD_HEADINGS.values() for h in names}
NOT_IN_READ = (qn("w:txbxContent"),)          # text a simple ATS skips


def is_pictograph(ch):
    o = ord(ch)
    if 0xE000 <= o <= 0xF8FF:                 # private use (icon fonts)
        return True
    if o >= 0x1F000:                          # emoji and pictographs
        return True
    if 0x2190 <= o <= 0x2BFF and unicodedata.category(ch) == "So":   # arrows, dingbats, symbols such as ✉ ☎
        return True
    return False


def para_text(p, skip_boxes=True):
    out = []
    for el in p.iter(qn("w:t"), qn("w:tab"), qn("w:br")):
        if skip_boxes and any(a.tag in NOT_IN_READ for a in el.iterancestors()):
            continue
        out.append(el.text or "" if el.tag == qn("w:t") else (" " if el.tag == qn("w:tab") else "\n"))
    return "".join(out)


def table_text(tbl):
    rows = []
    for tr in tbl.iter(qn("w:tr")):
        cells = []
        for tc in tr.findall(qn("w:tc")):
            cells.append(" ".join(t for t in (para_text(p) for p in tc.iter(qn("w:p"))) if t.strip()))
        rows.append(" | ".join(c for c in cells if c.strip()))
    return "\n".join(r for r in rows if r.strip())


def read_text(document):
    """Body text in the order a simple ATS reads it: paragraphs top to bottom, tables row by row,
    nothing from headers, footers, text boxes or shapes."""
    parts = []
    for el in document.element.body:
        if el.tag == qn("w:p"):
            t = para_text(el)
            if t.strip():
                parts.append(t.strip())
        elif el.tag == qn("w:tbl"):
            t = table_text(el)
            if t.strip():
                parts.append(t)
        elif el.tag == qn("w:sdt"):
            for p in el.iter(qn("w:p")):
                t = para_text(p)
                if t.strip():
                    parts.append(t.strip())
    return "\n".join(parts)


def header_footer_parts(document):
    seen = set()
    for s in document.sections:
        for kind in ("header", "first_page_header", "even_page_header", "footer", "first_page_footer",
                     "even_page_footer"):
            try:
                hf = getattr(s, kind)
            except Exception:
                continue
            if hf is None or hf.is_linked_to_previous and s is not document.sections[0]:
                continue
            el = hf._element
            if id(el) in seen:
                continue
            seen.add(id(el))
            yield kind, el


def join_words(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def contact_bits(text):
    bits = []
    if EMAIL_RE.search(text):
        bits.append("email")
    if PHONE_RE.search(text) and len(re.sub(r"\D", "", PHONE_RE.search(text).group(0))) >= 10:
        bits.append("phone")
    if LINKEDIN_RE.search(text):
        bits.append("LinkedIn")
    return bits


def guess_headings(document, name=""):
    heads = []
    first = True
    for p in document.element.body.iter(qn("w:p")):
        text = para_text(p).strip()
        if not text:
            continue
        if name and text.lower() == name.lower():
            first = False
            continue
        if first:
            if contact_bits(text):              # contact details above the name (as make_ats_template puts them)
                continue
            first = False
            if not text.isupper():              # the first line of a CV is normally the person's name
                continue
        if len(text) > 40 or len(text.split()) > 5 or text.endswith((".", ",")):
            continue
        ppr = p.find(qn("w:pPr"))
        style = ppr.find(qn("w:pStyle")).get(qn("w:val")) if ppr is not None and ppr.find(qn("w:pStyle")) is not None else ""
        runs = [r for r in p.iter(qn("w:r")) if "".join(t.text or "" for t in r.iter(qn("w:t"))).strip()]
        bold = runs and all(r.find(qn("w:rPr")) is not None and r.find(qn("w:rPr")).find(qn("w:b")) is not None
                            and r.find(qn("w:rPr")).find(qn("w:b")).get(qn("w:val")) not in ("0", "false") for r in runs)
        caps = text.isupper() and len(text) > 3
        if style.lower().startswith("heading") or bold or caps:
            heads.append(text)
    return heads


HINT_WORDS = {
    "experience": ["journey", "career", "history", "roles", "work", "jobs", "employment", "positions", "story"],
    "profile": ["bring", "about", "me", "summary", "statement", "intro", "introduction", "overview", "who"],
    "skills": ["strengths", "expertise", "abilities", "toolkit", "capabilities", "skillset", "skill", "know"],
    "education": ["learning", "study", "studies", "training", "academic", "school", "university"],
    "qualifications": ["certificates", "credentials", "accreditations", "certified"],
    "other": ["interests", "hobbies", "extras", "more", "personal", "beyond"],
}
DISPLAY = {"experience": "Experience", "profile": "Profile", "skills": "Key Skills", "education": "Education",
           "qualifications": "Qualifications", "other": "Additional Information", "earlier": "Earlier Career"}


def nearest_standard(heading):
    """A standard heading to suggest, in the same capitalisation style as the original."""
    words = set(re.sub(r"[^a-z ]", " ", heading.lower()).split())
    best = None
    for key, hints in HINT_WORDS.items():
        if words & set(hints) or any(words & set(n.split()) for n in STANDARD_HEADINGS[key]):
            best = DISPLAY[key]
            break
    options = [best] if best else ["Experience", "Key Skills"]
    if heading.isupper():
        options = [o.upper() for o in options]
    return " or ".join(options)


def fonts_used(document):
    names = set()
    root_parts = [document.element] + [el for _, el in header_footer_parts(document)]
    for root in root_parts:
        for f in root.iter(qn("w:rFonts")):
            for a in ("w:ascii", "w:hAnsi"):
                v = f.get(qn(a))
                if v:
                    names.add(v)
    try:
        n = document.styles["Normal"].font.name
        if n:
            names.add(n)
    except KeyError:
        pass
    return names


def check(path, expect=None, mp=None):
    d = docx.Document(path)
    body = d.element.body
    issues = []

    def add(code, severity, plain, detail=""):
        issues.append({"code": code, "severity": severity, "plain": plain, "detail": detail})

    body_text = read_text(d)

    # Contact details in headers or footers
    for kind, el in header_footer_parts(d):
        text = " ".join(para_text(p, skip_boxes=False) for p in el.iter(qn("w:p")))
        bits = contact_bits(text)
        missing_from_body = [b for b in bits if b not in contact_bits(body_text)]
        if missing_from_body:
            where = "page header" if "header" in kind else "page footer"
            add("contact_in_header", "high",
                f"Your {join_words(missing_from_body)} {'is' if len(missing_from_body) == 1 else 'are'} in the {where}. "
                f"Many application systems skip headers and footers, so they might not be read.",
                text.strip()[:120])

    # Columns
    for s in d.sections:
        cols = s._sectPr.find(qn("w:cols"))
        if cols is not None and (cols.get(qn("w:num")) or "1") not in ("0", "1"):
            add("multi_column", "high", "Your CV uses more than one column. Application systems often read columns "
                "across the page instead of down, mixing your sections together.", f"{cols.get(qn('w:num'))} columns")
            break

    # Text boxes
    boxes = [" ".join(t.text or "" for t in tb.iter(qn("w:t"))).strip() for tb in body.iter(qn("w:txbxContent"))]
    boxes = [b for b in dict.fromkeys(boxes) if b]
    if boxes:
        add("text_box", "high", "Some text is in text boxes. Application systems usually skip text boxes, so this "
            "text might not be read.", "; ".join(b[:60] for b in boxes[:4]))

    # Layout tables (one issue covering them all)
    tables, holds = [], set()
    for tbl in body.findall(qn("w:tbl")):
        t = table_text(tbl)
        if not t.strip():
            continue
        tables.append(t.replace("\n", " / ")[:80])
        holds.update(contact_bits(t))
        if YEAR_RE.search(t):
            holds.add("dates")
    if tables:
        n = len(tables)
        add("layout_table", "high" if holds else "medium",
            ("Part of your CV is" if n == 1 else f"{n} parts of your CV are") + " laid out in tables" +
            (f" (including {', '.join(sorted(holds))})" if holds else "") +
            ". Some application systems read tables out of order or skip them.", "; ".join(tables[:4]))

    # Images, shapes and icons
    drawings = len(list(body.iter(qn("w:drawing")))) + len(list(body.iter(qn("w:pict"))))
    if drawings - len(boxes) > 0:
        add("images_or_shapes", "medium", "Your CV contains images or drawn shapes (for example a photo, logo or "
            "decorative line). Application systems ignore them, and some struggle with the text around them.",
            f"{drawings} found")
    icon_chars = set()
    for r in body.iter(qn("w:r")):
        rpr = r.find(qn("w:rPr"))
        font = ""
        if rpr is not None and rpr.find(qn("w:rFonts")) is not None:
            font = (rpr.find(qn("w:rFonts")).get(qn("w:ascii")) or "").lower()
        txt = "".join(t.text or "" for t in r.iter(qn("w:t")))
        if r.find(qn("w:sym")) is not None or (font in SYMBOL_FONTS and txt.strip()):
            icon_chars.add(txt.strip() or "symbol")
        icon_chars.update(ch for ch in txt if is_pictograph(ch))
    if icon_chars:
        add("icons", "medium", "Your CV uses icons or symbols (for example beside your phone or email). Application "
            "systems can't read them and sometimes garble the text next to them.", " ".join(sorted(icon_chars))[:40])

    # Headings
    if mp and mp.get("section_names"):
        heads = [v for v in mp["section_names"].values() if v]
    else:
        heads = guess_headings(d, ((expect or {}).get("contact") or {}).get("full_name", ""))
    odd = []
    for h in heads:
        if re.sub(r"[^a-z ]", "", h.lower()).strip() not in ALL_STANDARD:
            odd.append(f"'{h}' (suggest: {nearest_standard(h)})")
    if odd:
        add("nonstandard_heading", "medium", "Some section headings aren't standard ones, which can confuse "
            "application systems: " + ", ".join(odd) + ".", "; ".join(odd))

    # Fonts
    unusual = sorted(f for f in fonts_used(d) if f.lower() not in COMMON_FONTS and f.lower() not in SYMBOL_FONTS
                     and not f.startswith("+"))
    if unusual:
        add("unusual_font", "note", "Your CV uses less common fonts (" + ", ".join(unusual) + "). Word files are "
            "usually read fine, but a common font is the safest choice.", ", ".join(unusual))

    # Read test
    rt = {"text_preview": body_text[:600], "chars": len(body_text)}
    if expect:
        missing, out_of_order = [], []
        low = body_text.lower()
        c = expect.get("contact") or {}
        for key, label in (("full_name", "your name"), ("email", "your email")):
            if c.get(key) and c[key].lower() not in low:
                missing.append(label)
        if c.get("phone"):
            digits = re.sub(r"\D", "", c["phone"])
            if digits and digits not in re.sub(r"\D", "", body_text):
                missing.append("your phone number")
        pos = 0
        for r in expect.get("roles", []):
            title = (r.get("title") or "").lower()
            if not title:
                continue
            i = low.find(title, pos)
            if i < 0:
                if low.find(title) >= 0:
                    out_of_order.append(f"{r.get('title')} ({r.get('company')})")
                else:
                    missing.append(f"job title '{r.get('title')}'")
                continue
            window = low[max(0, i - 200): i + 300]
            if r.get("company") and r["company"].lower() not in window:
                missing.append(f"company '{r['company']}' next to '{r.get('title')}'")
            years = [str(x[0]) for x in (r.get("start_ym"), r.get("end_ym")) if x and x[0]]
            if years and not any(y in window for y in years):
                missing.append(f"dates for '{r.get('title')}'")
            pos = i + len(title)
        rt["missing"], rt["out_of_order"] = missing, out_of_order
        if missing or out_of_order:
            add("read_test_failed", "high", "When read the way an application system reads it, your CV loses or "
                "scrambles: " + "; ".join(missing + [f"{x} out of order" for x in out_of_order]) + ".",
                "; ".join(missing + out_of_order))

    friendly = not any(i["severity"] in ("high", "medium") for i in issues)
    return {"ats_friendly": friendly, "issues": issues, "read_test": rt}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("docx")
    ap.add_argument("--expect")
    ap.add_argument("--map")
    a = ap.parse_args()
    expect = json.load(open(a.expect, encoding="utf-8")) if a.expect else None
    mp = json.load(open(a.map, encoding="utf-8")) if a.map else None
    print(json.dumps(check(a.docx, expect, mp), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
