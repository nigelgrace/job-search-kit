#!/usr/bin/env python3
"""Analyse a .docx template and print a JSON description of its layout.

Usage:
    python3 analyse_docx.py TEMPLATE.docx [--out analysis.json]

The output lists every top-level body element (paragraph or table) with its
index, text preview, paragraph style, formatting groups (runs with identical
formatting merged), bullet/numbering, alignment, spacing and indentation.
It also reports page setup, document default font, headers/footers and any
layout features that copy unreliably (text boxes, images, multi-column
sections, content controls).

The element indexes are what build_docx.py uses as "prototypes".
"""
import argparse
import json
import os
import sys

try:
    import docx
    from docx.oxml.ns import qn
except ImportError:
    sys.exit("python-docx is missing. Install it with: pip install python-docx --break-system-packages")


def attr(el, path, name="w:val"):
    if el is None:
        return None
    node = el.find(path) if path else el
    if node is None:
        return None
    return node.get(qn(name))


def run_format(r):
    rpr = r.find(qn("w:rPr"))
    fmt = {}
    if rpr is None:
        return fmt
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is not None:
        fmt["font"] = fonts.get(qn("w:ascii")) or fonts.get(qn("w:hAnsi")) or fonts.get(qn("w:asciiTheme"))
    sz = attr(rpr, qn("w:sz"))
    if sz:
        fmt["size_pt"] = int(sz) / 2
    for tag, key in (("w:b", "bold"), ("w:i", "italic"), ("w:caps", "caps"),
                     ("w:smallCaps", "small_caps"), ("w:u", "underline")):
        node = rpr.find(qn(tag))
        if node is not None and node.get(qn("w:val")) not in ("0", "false", "none"):
            fmt[key] = True
    color = attr(rpr, qn("w:color"))
    if color and color != "auto":
        fmt["colour"] = color
    style = attr(rpr, qn("w:rStyle"))
    if style:
        fmt["char_style"] = style
    return fmt


def run_text(r):
    out = []
    for child in r:
        if child.tag == qn("w:t"):
            out.append(child.text or "")
        elif child.tag == qn("w:tab"):
            out.append("\t")
        elif child.tag in (qn("w:br"), qn("w:cr")):
            out.append("\n")
    return "".join(out)


def para_runs(p):
    """Runs directly in the paragraph or inside hyperlinks."""
    runs = []
    for child in p:
        if child.tag == qn("w:r"):
            runs.append(child)
        elif child.tag in (qn("w:hyperlink"), qn("w:fldSimple")):
            runs.extend(child.findall(qn("w:r")))
    return runs


def link_kinds(runs):
    """For each run (by position): "code" (field machinery), "hyperlink", "field link" or None."""
    kinds, depth, in_display, instr = {}, 0, False, ""
    for child in runs:
        fc = child.find(qn("w:fldChar"))
        if fc is not None:
            t = fc.get(qn("w:fldCharType"))
            if t == "begin":
                depth, in_display, instr = depth + 1, False, ""
            elif t == "separate":
                in_display = True
            elif t == "end":
                depth, in_display = max(0, depth - 1), False
            kinds[id(child)] = "code"
            continue
        it = child.find(qn("w:instrText"))
        if it is not None:
            instr += it.text or ""
            kinds[id(child)] = "code"
            continue
        parent = child.getparent().tag
        if parent == qn("w:hyperlink") or (parent == qn("w:fldSimple") and "HYPERLINK" in (child.getparent().get(qn("w:instr")) or "").upper()):
            kinds[id(child)] = "hyperlink"
        elif depth and in_display and instr.strip().upper().startswith("HYPERLINK"):
            kinds[id(child)] = "field link"
        else:
            kinds[id(child)] = None
    return kinds


def format_groups(p):
    groups = []
    runs = para_runs(p)
    kinds = link_kinds(runs)
    for r in runs:
        if kinds.get(id(r)) == "code":
            continue
        fmt = run_format(r)
        if kinds.get(id(r)):
            fmt["link"] = kinds[id(r)]
        text = run_text(r)
        # Same rule as build_docx.fill_paragraph: a whitespace-only run (such as a lone tab) is a
        # separator group of its own. It is kept as it is and takes no segment.
        separator = text != "" and text.strip() == "" and "\n" not in text
        if groups and groups[-1]["format"] == fmt and not separator and not groups[-1].get("separator"):
            groups[-1]["text"] += text
        else:
            groups.append({"format": fmt, "text": text})
            if separator:
                groups[-1]["separator"] = True
    return groups


def para_info(p, styles):
    ppr = p.find(qn("w:pPr"))
    info = {}
    style_id = attr(ppr, qn("w:pStyle")) if ppr is not None else None
    info["style"] = styles.get(style_id, style_id) if style_id else "Normal (default)"
    groups = format_groups(p)
    info["text"] = "".join(g["text"] for g in groups)[:160]
    info["format_groups"] = [{"text": g["text"][:60], **g["format"], **({"separator": True} if g.get("separator") else {})}
                             for g in groups if g["text"].strip() or g["format"] or g.get("separator")]
    if ppr is not None:
        numpr = ppr.find(qn("w:numPr"))
        if numpr is not None:
            info["bullet_or_numbered"] = {"numId": attr(numpr, qn("w:numId")), "level": attr(numpr, qn("w:ilvl"))}
        jc = attr(ppr, qn("w:jc"))
        if jc:
            info["alignment"] = jc
        sp = ppr.find(qn("w:spacing"))
        if sp is not None:
            info["spacing"] = {k: sp.get(qn("w:" + k)) for k in ("before", "after", "line") if sp.get(qn("w:" + k))}
        ind = ppr.find(qn("w:ind"))
        if ind is not None:
            info["indent"] = {k: ind.get(qn("w:" + k)) for k in ("left", "hanging", "firstLine") if ind.get(qn("w:" + k))}
        tabs = ppr.find(qn("w:tabs"))
        if tabs is not None:
            info["tab_stops"] = [{"pos": t.get(qn("w:pos")), "align": t.get(qn("w:val"))} for t in tabs.findall(qn("w:tab"))]
        if ppr.find(qn("w:pBdr")) is not None:
            info["has_border_line"] = True
    if p.findall(".//" + qn("w:drawing")) or p.findall(".//" + qn("w:pict")):
        info["contains_image_or_shape"] = True
    if p.findall(".//" + qn("w:txbxContent")):
        info["contains_text_box"] = True
    return info


def table_info(tbl, styles):
    rows = tbl.findall(qn("w:tr"))
    cells = []
    paragraphs = []
    for ri, tr in enumerate(rows):
        for ci, tc in enumerate(tr.findall(qn("w:tc"))):
            for pi, p in enumerate(tc.findall(qn("w:p"))):
                pinf = para_info(p, styles)
                paragraphs.append({"row": ri, "cell": ci, "para": pi, **pinf})
            cells.append((ri, ci))
    borders = tbl.find(qn("w:tblPr") + "/" + qn("w:tblBorders"))
    visible = False
    if borders is not None:
        for b in borders:
            if b.get(qn("w:val")) not in (None, "nil", "none"):
                visible = True
    return {
        "rows": len(rows),
        "cells": len(cells),
        "visible_borders": visible,
        "paragraphs_in_order": paragraphs,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("template")
    ap.add_argument("--out")
    args = ap.parse_args()

    d = docx.Document(args.template)
    styles = {s.style_id: s.name for s in d.styles}
    body = d.element.body

    elements = []
    warnings = []
    for idx, el in enumerate(body):
        if el.tag == qn("w:p"):
            info = para_info(el, styles)
            elements.append({"index": idx, "type": "paragraph", **info})
            if info.get("contains_text_box"):
                warnings.append(f"Element {idx} contains a text box. Text boxes copy unreliably.")
            if info.get("contains_image_or_shape"):
                warnings.append(f"Element {idx} contains an image or shape (photo, logo or drawn line).")
        elif el.tag == qn("w:tbl"):
            elements.append({"index": idx, "type": "table", **table_info(el, styles)})
        elif el.tag == qn("w:sectPr"):
            continue
        elif el.tag == qn("w:sdt"):
            elements.append({"index": idx, "type": "content_control", "text": "".join(el.itertext())[:160]})
            warnings.append(f"Element {idx} is a content control. It will be copied but may not refill cleanly.")

    sections = []
    for s in d.sections:
        sect = {
            "page_width_cm": round(s.page_width.cm, 2) if s.page_width else None,
            "page_height_cm": round(s.page_height.cm, 2) if s.page_height else None,
            "margins_cm": {
                "top": round(s.top_margin.cm, 2) if s.top_margin is not None else None,
                "bottom": round(s.bottom_margin.cm, 2) if s.bottom_margin is not None else None,
                "left": round(s.left_margin.cm, 2) if s.left_margin is not None else None,
                "right": round(s.right_margin.cm, 2) if s.right_margin is not None else None,
            },
            "header_text": " | ".join(p.text for p in s.header.paragraphs if p.text.strip()),
            "footer_text": " | ".join(p.text for p in s.footer.paragraphs if p.text.strip()),
        }
        cols = s._sectPr.find(qn("w:cols"))
        if cols is not None and cols.get(qn("w:num")) and int(cols.get(qn("w:num"))) > 1:
            sect["columns"] = int(cols.get(qn("w:num")))
            warnings.append("The page uses more than one column. Multi-column layouts copy unreliably.")
        sections.append(sect)

    default_font = {}
    try:
        normal = d.styles["Normal"]
        if normal.font.name:
            default_font["font"] = normal.font.name
        if normal.font.size:
            default_font["size_pt"] = normal.font.size.pt
    except KeyError:
        pass
    rpr_default = d.styles.element.find(qn("w:docDefaults") + "/" + qn("w:rPrDefault") + "/" + qn("w:rPr"))
    if rpr_default is not None and "font" not in default_font:
        f = rpr_default.find(qn("w:rFonts"))
        if f is not None:
            default_font["font"] = f.get(qn("w:ascii")) or f.get(qn("w:asciiTheme"))
        sz = rpr_default.find(qn("w:sz"))
        if sz is not None and "size_pt" not in default_font:
            default_font["size_pt"] = int(sz.get(qn("w:val"))) / 2

    uses_tables = any(e["type"] == "table" for e in elements)
    try:                                   # ATS summary, from the same folder's ats_check.py
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import ats_check
        a = ats_check.check(args.template)
        ats = {"ats_friendly": a["ats_friendly"],
               "issues": [{"code": i["code"], "severity": i["severity"], "plain": i["plain"]} for i in a["issues"]]}
    except Exception as e:                 # never let the ATS summary stop the analysis
        ats = {"error": str(e)}
    result = {
        "default_font": default_font,
        "uses_tables": uses_tables,
        "sections": sections,
        "elements": elements,
        "warnings": warnings,
        "ats": ats,
    }
    out = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(out)
        print(f"Wrote {args.out} ({len(elements)} elements, {len(warnings)} warnings)")
    else:
        print(out)


if __name__ == "__main__":
    main()
