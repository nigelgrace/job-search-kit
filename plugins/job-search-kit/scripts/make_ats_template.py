#!/usr/bin/env python3
"""Make an ATS-safe copy of a CV template while keeping its look.

Usage:
    python3 make_ats_template.py IN.docx OUT.docx

What it changes (and nothing else):
- Contact details in the page header or footer are copied to the top of the page body
  (same formatting) and removed from the header and footer. Page numbers stay.
- Text boxes: their paragraphs move into the body where the text box was.
- Multiple columns become one column.
- Layout tables become ordinary paragraphs. A row such as [Job title | Dates] becomes one
  paragraph with the cells' own formatting, separated by tabs, with tab stops where the cells
  started (a right-aligned cell gets a right tab at the margin, so dates stay on the right).
- Icons (symbol fonts, emoji and pictographs) are removed.
- Images and shapes are removed. A drawn horizontal line becomes a paragraph border
  in the same colour where it can be recognised.

Fonts, sizes, colours, bullets, spacing and margins are untouched.
Prints JSON: {"output", "changes": [...], "could_not_convert": [...], "remaining_issues": [...]}.
"""
import copy
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import docx
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
except ImportError:
    sys.exit("python-docx is missing. Install it with: pip install python-docx --break-system-packages")

import ats_check  # noqa: E402
import build_docx  # noqa: E402

V_NS = "urn:schemas-microsoft-com:vml"
O_NS = "urn:schemas-microsoft-com:office:office"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
MC_NS = "http://schemas.openxmlformats.org/markup-compatibility/2006"
R_ID = qn("r:id")


def text_of(el):
    return "".join(t.text or "" for t in el.iter(qn("w:t")))


def is_field_only(p):
    """A paragraph that only holds a field such as a page number."""
    instr = " ".join([f.get(qn("w:instr")) or "" for f in p.iter(qn("w:fldSimple"))] +
                     [i.text or "" for i in p.iter(qn("w:instrText"))]).upper()
    if not instr:
        return False
    plain = re.sub(r"\d+", "", text_of(p)).strip(" |-/of")
    return bool(re.search(r"\b(PAGE|NUMPAGES|SECTIONPAGES|DATE)\b", instr)) and not plain


def top_run(el, para):
    """The child of `para` that contains `el` (a run, hyperlink or similar)."""
    node = el
    while node is not None and node.getparent() is not para:
        node = node.getparent()
    return node


def ensure_ppr(p):
    ppr = p.find(qn("w:pPr"))
    if ppr is None:
        ppr = OxmlElement("w:pPr")
        p.insert(0, ppr)
    return ppr


# pPr children must appear in schema order; these are the ones we add.
PPR_ORDER = ["w:pStyle", "w:keepNext", "w:keepLines", "w:pageBreakBefore", "w:framePr", "w:widowControl",
             "w:numPr", "w:suppressLineNumbers", "w:pBdr", "w:shd", "w:tabs", "w:suppressAutoHyphens", "w:kinsoku",
             "w:wordWrap", "w:overflowPunct", "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN", "w:bidi",
             "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind", "w:contextualSpacing", "w:mirrorIndents",
             "w:suppressOverlap", "w:jc", "w:textDirection", "w:textAlignment", "w:textboxTightWrap",
             "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange"]


def put_in_ppr(ppr, el):
    order = {qn(t): i for i, t in enumerate(PPR_ORDER)}
    mine = order.get(el.tag, 99)
    for i, child in enumerate(list(ppr)):
        if order.get(child.tag, 99) > mine:
            child.addprevious(el)
            return
    ppr.append(el)


def set_tabs(p, stops):
    ppr = ensure_ppr(p)
    tabs = ppr.find(qn("w:tabs"))
    if tabs is None:
        tabs = OxmlElement("w:tabs")
        put_in_ppr(ppr, tabs)
    existing = {(t.get(qn("w:val")), t.get(qn("w:pos"))) for t in tabs.findall(qn("w:tab"))}
    for val, pos in stops:
        if (val, str(pos)) not in existing:
            t = OxmlElement("w:tab")
            t.set(qn("w:val"), val)
            t.set(qn("w:pos"), str(int(pos)))
            tabs.append(t)


def para_align(p):
    ppr = p.find(qn("w:pPr"))
    jc = ppr.find(qn("w:jc")) if ppr is not None else None
    return jc.get(qn("w:val")) if jc is not None else "left"


def set_align_left(p):
    ppr = p.find(qn("w:pPr"))
    jc = ppr.find(qn("w:jc")) if ppr is not None else None
    if jc is not None and jc.get(qn("w:val")) in ("right", "end", "center"):
        ppr.remove(jc)


def content_children(p):
    return [c for c in p if c.tag != qn("w:pPr")]


def tab_run():
    r = OxmlElement("w:r")
    r.append(OxmlElement("w:tab"))
    return r


def relink_moved(el, src_part, dst_part):
    """Copy hyperlink relationships for content moved from a header or footer into the body."""
    for node in el.iter():
        rid = node.get(R_ID)
        if rid and node.tag == qn("w:hyperlink") and rid in src_part.rels:
            node.set(R_ID, dst_part.relate_to(src_part.rels[rid].target_ref, RT.HYPERLINK, is_external=True))
        elif rid:
            node.attrib.pop(R_ID, None)


def strip_pictures(el):
    for tag in (qn("w:drawing"), qn("w:pict"), "{%s}AlternateContent" % MC_NS):
        for d in list(el.iter(tag)):
            if d.getparent() is not None:
                d.getparent().remove(d)


def text_width_twips(section):
    return int(section.page_width.twips - section.left_margin.twips - section.right_margin.twips)


# ---------------------------------------------------------------------------

def move_header_contact(d, changes):
    body = d.element.body
    first_section = d.sections[0]
    sources = []
    kinds = ["first_page_header", "header", "footer", "first_page_footer"] if first_section.different_first_page_header_footer \
        else ["header", "footer"]
    seen = set()
    for kind in kinds:
        hf = getattr(first_section, kind)
        if hf is None or id(hf._element) in seen:
            continue
        seen.add(id(hf._element))
        text = " ".join(text_of(p) for p in hf._element.iter(qn("w:p")))
        if ats_check.contact_bits(text):
            sources.append((kind, hf))
    if not sources:
        return
    moved_texts = []
    insert_at = 0
    for kind, hf in sources:
        is_header = "header" in kind
        for child in list(hf._element):
            if child.tag not in (qn("w:p"), qn("w:tbl")):
                continue
            t = text_of(child).strip()
            if not t or (child.tag == qn("w:p") and is_field_only(child)):
                continue
            if not is_header and not ats_check.contact_bits(t):
                continue                 # from footers, move only contact lines
            new = copy.deepcopy(child)
            relink_moved(new, hf.part, d.part)
            strip_pictures(new)
            # header paragraph styles carry header tab stops; keep them, they're harmless
            body.insert(insert_at, new)
            insert_at += 1
            moved_texts.append(re.sub(r"\s+", " ", t))
    # remove the moved lines from every header and footer in every section
    for s in d.sections:
        for kind in ("header", "first_page_header", "even_page_header", "footer", "first_page_footer",
                     "even_page_footer"):
            try:
                hf = getattr(s, kind)
            except Exception:
                continue
            if hf is None or hf.is_linked_to_previous and s is not d.sections[0]:
                continue
            el = hf._element
            for child in list(el):
                if child.tag in (qn("w:p"), qn("w:tbl")) and re.sub(r"\s+", " ", text_of(child).strip()) in moved_texts:
                    el.remove(child)
            if el.find(qn("w:p")) is None:
                el.append(OxmlElement("w:p"))
    changes.append(f"Moved {len(moved_texts)} line(s) with your name and contact details from the page "
                   f"{'header' if any('header' in k for k, _ in sources) else 'footer'} to the top of the page.")


def unbox_text_boxes(d, changes):
    body = d.element.body
    n = 0
    for host in list(body.iter(qn("w:p"))):
        boxes = list(host.iter(qn("w:txbxContent")))
        if not boxes or any(a.tag == qn("w:txbxContent") for a in host.iterancestors()):
            continue
        done_texts = set()
        for box in boxes:
            key = text_of(box).strip()
            if not key or key in done_texts:
                continue
            done_texts.add(key)
            for item in box:
                if item.tag in (qn("w:p"), qn("w:tbl")):
                    host.addprevious(copy.deepcopy(item))
            n += 1
        for box in boxes:
            r = top_run(box, host)
            if r is not None and r.getparent() is host:
                host.remove(r)
        if not text_of(host).strip() and host.find(qn("w:r")) is None and host.getparent() is not None:
            host.getparent().remove(host)
    if n:
        changes.append(f"Moved the text out of {n} text box(es) into the page.")


def single_column(d, changes):
    changed = False
    for s in d.sections:
        cols = s._sectPr.find(qn("w:cols"))
        if cols is not None and (cols.get(qn("w:num")) or "1") not in ("0", "1"):
            for c in list(cols):
                cols.remove(c)
            cols.attrib.pop(qn("w:num"), None)
            cols.attrib.pop(qn("w:sep"), None)
            cols.attrib.pop(qn("w:equalWidth"), None)
            changed = True
    if changed:
        changes.append("Changed the layout to a single column.")


def flatten_tables(d, changes, problems):
    body = d.element.body
    width = text_width_twips(d.sections[0])
    converted = 0
    for tbl in list(body.findall(qn("w:tbl"))):
        if not text_of(tbl).strip():
            continue
        if tbl.find(".//" + qn("w:tc") + "/" + qn("w:tbl")) is not None:
            problems.append("A table inside another table was left as it is.")
            continue
        grid = [int(g.get(qn("w:w")) or 0) for g in tbl.findall(qn("w:tblGrid") + "/" + qn("w:gridCol"))]
        out = []
        for tr in tbl.findall(qn("w:tr")):
            cells, col = [], 0
            for tc in tr.findall(qn("w:tc")):
                tcpr = tc.find(qn("w:tcPr"))
                span = 1
                if tcpr is not None and tcpr.find(qn("w:gridSpan")) is not None:
                    span = int(tcpr.find(qn("w:gridSpan")).get(qn("w:val")) or 1)
                start = sum(grid[:col]) if grid else 0
                w = sum(grid[col:col + span]) if grid else 0
                paras = [p for p in tc.findall(qn("w:p")) if text_of(p).strip()]
                cells.append({"start": start, "width": w, "paras": paras})
                col += span
            filled = [c for c in cells if c["paras"]]
            if not filled:
                continue
            if len(filled) == 1:
                out += [copy.deepcopy(p) for p in filled[0]["paras"]]
                continue
            line = copy.deepcopy(filled[0]["paras"][0])
            set_align_left(line)
            stops = []
            for k, c in enumerate(filled[1:], start=1):
                p = c["paras"][0]
                align = para_align(p)
                last = k == len(filled) - 1
                if align in ("right", "end") and last:
                    stops.append(("right", width))
                elif align == "center":
                    stops.append(("center", c["start"] + c["width"] // 2))
                else:
                    stops.append(("left", c["start"]))
                line.append(tab_run())
                for child in content_children(p):
                    line.append(copy.deepcopy(child))
            set_tabs(line, stops)
            out.append(line)
            for c in filled:
                out += [copy.deepcopy(p) for p in c["paras"][1:]]
        for p in out:
            tbl.addprevious(p)
        body.remove(tbl)
        converted += 1
    if converted:
        changes.append(f"Turned {converted} layout table(s) into ordinary lines, keeping dates and other "
                       f"right-hand text on the right with a tab.")


def remove_icons(d, changes):
    n = 0
    for p in d.element.body.iter(qn("w:p")):
        for r in list(p.iter(qn("w:r"))):
            rpr = r.find(qn("w:rPr"))
            font = ""
            if rpr is not None and rpr.find(qn("w:rFonts")) is not None:
                font = (rpr.find(qn("w:rFonts")).get(qn("w:ascii")) or "").lower()
            if r.find(qn("w:sym")) is not None or (font in ats_check.SYMBOL_FONTS and text_of(r).strip()):
                r.getparent().remove(r)
                n += 1
                continue
            for t in r.findall(qn("w:t")):
                if t.text and any(ats_check.is_pictograph(ch) for ch in t.text):
                    marked = "".join("\0" if ats_check.is_pictograph(ch) else ch for ch in t.text)
                    t.text = re.sub(r"\0\s?", "", marked)      # drop the icon and the space after it
                    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
                    n += 1
    if n:
        changes.append(f"Removed {n} icon(s) or symbol(s).")


def line_colour(pic):
    for node in pic.iter():
        for attr in ("fillcolor", "strokecolor"):
            v = node.get(attr)
            if v and re.match(r"#?[0-9A-Fa-f]{6}$", v):
                return v.lstrip("#").upper()
        if node.tag == "{%s}srgbClr" % A_NS and node.get("val"):
            return node.get("val").upper()
    return "auto"


def is_horizontal_line(pic):
    for node in pic.iter():
        if node.get("{%s}hr" % O_NS) in ("t", "true"):
            return True
        if node.tag == "{%s}line" % V_NS:
            return True
        if node.tag == "{%s}prstGeom" % A_NS and node.get("prst") in ("line", "straightConnector1"):
            return True
    ext = pic.find(".//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}extent")
    if ext is not None:
        cx, cy = int(ext.get("cx") or 0), int(ext.get("cy") or 0)
        if cy and cx / cy > 40:
            return True
    return False


def replace_pictures(d, changes):
    lines = removed = 0
    for p in list(d.element.body.iter(qn("w:p"))):
        pics = [x for x in p.iter(qn("w:drawing"), qn("w:pict"))
                if not any(a.tag in (qn("w:drawing"), qn("w:pict")) for a in x.iterancestors())]
        if not pics:
            continue
        for pic in pics:
            if pic.getparent() is None:
                continue
            if is_horizontal_line(pic):
                ppr = ensure_ppr(p)
                if ppr.find(qn("w:pBdr")) is None:
                    bdr = OxmlElement("w:pBdr")
                    b = OxmlElement("w:bottom")
                    b.set(qn("w:val"), "single")
                    b.set(qn("w:sz"), "8")
                    b.set(qn("w:space"), "1")
                    b.set(qn("w:color"), line_colour(pic))
                    bdr.append(b)
                    put_in_ppr(ppr, bdr)
                lines += 1
            else:
                removed += 1
            r = top_run(pic, p)
            if r is not None and r.getparent() is p:
                p.remove(r)
            elif pic.getparent() is not None:
                pic.getparent().remove(pic)
    if lines:
        changes.append(f"Replaced {lines} drawn line(s) with a matching line under the paragraph.")
    if removed:
        changes.append(f"Removed {removed} image(s) or shape(s), such as a photo or logo.")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, out = sys.argv[1:]
    d = docx.Document(src)
    changes, problems = [], []
    for step in (move_header_contact, unbox_text_boxes, single_column):
        step(d, changes)
    flatten_tables(d, changes, problems)
    remove_icons(d, changes)
    replace_pictures(d, changes)
    d.save(out)
    build_docx.slim(out)
    after = ats_check.check(out)
    remaining = [i["plain"] for i in after["issues"] if i["severity"] in ("high", "medium")]
    print(json.dumps({"output": out, "changes": changes or ["Nothing needed changing."],
                      "could_not_convert": problems, "remaining_issues": remaining}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
