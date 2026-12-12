#!/usr/bin/env python3
"""Low-level builder: make a .docx by cloning a template's own paragraphs and tables.

Every block in the output is a copy of a "prototype" element taken from the
template, with only its text replaced. Fonts, sizes, bullets, spacing,
borders, tab stops, tables, margins, headers and footers therefore stay
exactly as the user designed them.

Normally you don't call this directly: make_documents.py assembles the spec
and calls build(). Direct use:

    python3 build_docx.py TEMPLATE.docx SPEC.json OUTPUT.docx
    python3 build_docx.py --slim FILE.docx        # shrink a .docx in place

SPEC.json:
{
  "prototypes": {"name": 0, "bullet": 6, ...},   # role name -> element index (from analyse_docx.py)
  "blocks": [
    {"proto": "name", "keep": true},                              # copy unchanged
    {"proto": "role_header", "segments": ["Title", ", Company", "2021 - Present"]},
    {"proto": "role_table", "paragraphs": [["Title"], ["2021 - Present"]]},
    {"proto": "bullet", "segments": ["Cut month-end close from 10 to 5 days."]}
  ]
}

"segments" fill the prototype paragraph's formatting groups in order
(consecutive runs with identical formatting form one group; whitespace-only
groups such as a lone tab are kept as separators). Extra segments join the
last group; unused groups are removed. For a table prototype, "paragraphs"
gives one segment list per paragraph in the table in reading order.
Use "\\t" for a tab and "\\n" for a line break inside a segment.
"""
import copy
import json
import os
import re
import sys
import zipfile

try:
    import docx
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from lxml import etree
except ImportError:
    sys.exit("python-docx or lxml is missing. Install with: pip install python-docx --break-system-packages")

# Never resolve entities, load DTDs or touch the network when parsing XML from a .docx.
SAFE_XML_PARSER = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
MAX_ZIP_TOTAL = 50 * 1024 * 1024     # uncompressed bytes, whole .docx
MAX_ZIP_PART = 15 * 1024 * 1024      # uncompressed bytes, any one part


LINK_PARENTS = ("w:hyperlink", "w:fldSimple")


def runs_of(p):
    """Runs directly in the paragraph, or inside a hyperlink or simple field."""
    runs = []
    for child in p:
        if child.tag == qn("w:r"):
            runs.append(child)
        elif child.tag in (qn(t) for t in LINK_PARENTS):
            runs.extend(child.findall(qn("w:r")))
    return runs


def is_field_code(r):
    """True for the hidden machinery of a complex field (begin/separate/end markers and the instruction)."""
    return r.find(qn("w:fldChar")) is not None or r.find(qn("w:instrText")) is not None


def link_containers(runs):
    """Map each run to the link it belongs to (a hyperlink element, simple field or complex field), or None."""
    out, depth, field_no, in_display = {}, 0, 0, False
    for r in runs:
        fc = r.find(qn("w:fldChar"))
        if fc is not None:
            kind = fc.get(qn("w:fldCharType"))
            if kind == "begin":
                depth += 1
                field_no += 1
                in_display = False
            elif kind == "separate":
                in_display = True
            elif kind == "end":
                depth = max(0, depth - 1)
                in_display = False
            continue
        parent = r.getparent()
        if parent.tag in (qn(t) for t in LINK_PARENTS):
            out[id(r)] = ("element", id(parent))
        elif depth and in_display:
            out[id(r)] = ("field", field_no)
        else:
            out[id(r)] = None
    return out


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


def rpr_key(r):
    rpr = r.find(qn("w:rPr"))
    return etree.tostring(rpr) if rpr is not None else b""


def set_run_text(r, text):
    for child in list(r):
        if child.tag != qn("w:rPr"):
            r.remove(child)
    parts, buf = [], ""
    for ch in text:
        if ch in ("\t", "\n"):
            if buf:
                parts.append(("t", buf))
                buf = ""
            parts.append(("tab" if ch == "\t" else "br", None))
        else:
            buf += ch
    if buf:
        parts.append(("t", buf))
    for kind, val in parts:
        if kind == "t":
            t = OxmlElement("w:t")
            t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            t.text = val
            r.append(t)
        else:
            r.append(OxmlElement("w:" + kind))


def remove_run(r):
    parent = r.getparent()
    parent.remove(r)
    if parent.tag in (qn(t) for t in LINK_PARENTS) and not parent.findall(qn("w:r")):
        parent.getparent().remove(parent)


def fill_paragraph(p, segments):
    for junk in p.findall(qn("w:proofErr")):
        p.remove(junk)
    all_runs = runs_of(p)
    where = link_containers(all_runs)
    runs = [r for r in all_runs if not is_field_code(r)]
    groups = []
    for r in runs:
        key = (rpr_key(r), where.get(id(r)))      # a link's text never merges with the text around it
        txt = run_text(r)
        separator = txt != "" and txt.strip() == "" and "\n" not in txt
        if groups and groups[-1]["key"] == key and not separator and not groups[-1]["separator"]:
            groups[-1]["runs"].append(r)
        else:
            groups.append({"key": key, "runs": [r], "separator": separator})
    content_groups = [g for g in groups if not g["separator"]]

    if not segments:
        for r in runs:
            remove_run(r)
        return

    if not content_groups:
        r = OxmlElement("w:r")
        ppr = p.find(qn("w:pPr"))
        if ppr is not None and ppr.find(qn("w:rPr")) is not None:
            r.append(copy.deepcopy(ppr.find(qn("w:rPr"))))
        p.append(r)
        set_run_text(r, "".join(segments))
        return

    segs = list(segments)
    if len(segs) > len(content_groups):
        joined = " ".join(s for s in segs[len(content_groups) - 1:] if s)
        segs = segs[:len(content_groups) - 1] + [joined]

    kept_first_runs = []
    for i, g in enumerate(content_groups):
        if i < len(segs):
            first, rest = g["runs"][0], g["runs"][1:]
            set_run_text(first, segs[i])
            kept_first_runs.append(first)
            for r in rest:
                remove_run(r)
        else:
            for r in g["runs"]:
                remove_run(r)
    # Tidy up after empty segments:
    # - remove runs left completely empty (text cleared, nothing else inside such as a field or picture)
    # - collapse a separator that directly follows another separator (an empty middle segment)
    # - remove separators left trailing at the end
    # A separator at the very start of the paragraph is kept: templates use it for indentation.
    prev_sep = False
    for r in list(runs_of(p)):
        txt = run_text(r)
        if txt == "":
            if all(c.tag == qn("w:rPr") for c in r):
                remove_run(r)
            continue
        if txt.strip() == "" and "\n" not in txt:
            if prev_sep:
                remove_run(r)
            prev_sep = True
        else:
            prev_sep = False
    remaining = [r for r in runs_of(p) if not is_field_code(r)]
    while remaining and run_text(remaining[-1]).strip() == "":
        remove_run(remaining[-1])
        remaining = [r for r in runs_of(p) if not is_field_code(r)]


def paragraphs_in(el):
    if el.tag == qn("w:p"):
        return [el]
    return list(el.iter(qn("w:p")))


EMAIL_RE = re.compile(r"[\w.+'-]+@[\w-]+(?:\.[\w-]+)+")
URL_RE = re.compile(r"(?:https?://|www\.)[^\s|,;]+|\b(?:[\w-]+\.)+(?:com|co\.uk|org\.uk|org|net|io|uk|me|dev|info|ie|eu)(?:/[^\s|,;]*)?",
                    re.I)
INSTR_URL = re.compile(r'HYPERLINK\s+"([^"]*)"', re.I)


def link_target(text, old_target=""):
    """The address a link should point to, judged from its visible text. None = keep the old address."""
    text = (text or "").strip()
    if not text:
        return None
    m = EMAIL_RE.search(text)
    if m:
        return "mailto:" + m.group(0)
    if (old_target or "").lower().startswith("tel:"):
        digits = re.sub(r"[^\d+]", "", text)
        return "tel:" + digits if len(digits) >= 7 else None
    m = URL_RE.search(text)
    if m:
        url = m.group(0).rstrip(".)")
        return url if re.match(r"https?://", url, re.I) else "https://" + url
    return None


def relink(document):
    """After filling, make every link in the body point to what its text now says.

    - Hyperlinks keep working and get the new address (old addresses are never left behind).
    - Simple and complex HYPERLINK fields get their instruction rewritten.
    - A link whose text was emptied is removed completely, so no invisible link is left.
    Returns a list of (visible text, new address) for the report.
    """
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    part = document.part
    changes = []
    body = document.element.body
    for p in body.iter(qn("w:p")):
        # Hyperlink elements
        for h in list(p.iter(qn("w:hyperlink"))):
            rid = h.get(qn("r:id"))
            text = "".join(t.text or "" for t in h.iter(qn("w:t")))
            if not text.strip():
                h.getparent().remove(h)
                continue
            if not rid:
                continue               # an anchor inside the document
            old = part.rels[rid].target_ref if rid in part.rels else ""
            new = link_target(text, old)
            if new and new != old:
                h.set(qn("r:id"), part.relate_to(new, RT.HYPERLINK, is_external=True))
                changes.append((text.strip(), new))
        # Simple fields
        for f in list(p.iter(qn("w:fldSimple"))):
            instr = f.get(qn("w:instr")) or ""
            if not instr.strip().upper().startswith("HYPERLINK"):
                continue
            text = "".join(t.text or "" for t in f.iter(qn("w:t")))
            if not text.strip():
                f.getparent().remove(f)
                continue
            m = INSTR_URL.search(instr)
            new = link_target(text, m.group(1) if m else "")
            if new:
                f.set(qn("w:instr"), f' HYPERLINK "{new}" ')
                changes.append((text.strip(), new))
        # Complex fields (begin, instruction, separate, visible text, end)
        runs = [r for r in p.iter(qn("w:r"))]
        i = 0
        while i < len(runs):
            fc = runs[i].find(qn("w:fldChar"))
            if fc is None or fc.get(qn("w:fldCharType")) != "begin":
                i += 1
                continue
            j, depth, sep = i + 1, 1, None
            while j < len(runs) and depth:
                c = runs[j].find(qn("w:fldChar"))
                if c is not None:
                    kind = c.get(qn("w:fldCharType"))
                    if kind == "begin":
                        depth += 1
                    elif kind == "end":
                        depth -= 1
                    elif kind == "separate" and depth == 1 and sep is None:
                        sep = j
                j += 1
            end = j - 1
            if depth or sep is None:
                i = j
                continue
            instr_runs = [r for r in runs[i + 1:sep] if r.find(qn("w:instrText")) is not None]
            instr = "".join(t.text or "" for r in instr_runs for t in r.iter(qn("w:instrText")))
            if instr.strip().upper().startswith("HYPERLINK"):
                shown = "".join(run_text(r) for r in runs[sep + 1:end])
                if not shown.strip():
                    for r in runs[i:end + 1]:
                        if r.getparent() is not None:
                            r.getparent().remove(r)
                else:
                    m = INSTR_URL.search(instr)
                    new = link_target(shown, m.group(1) if m else "")
                    if new and instr_runs:
                        first = instr_runs[0].find(qn("w:instrText"))
                        first.text = f' HYPERLINK "{new}" '
                        first.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
                        for r in instr_runs[1:]:
                            r.getparent().remove(r)
                        changes.append((shown.strip(), new))
            i = end + 1
    # Remove link addresses nothing points to any more (for example an old email address),
    # so they don't stay hidden inside the file.
    used = set(document.element.xpath("//@r:id"))
    for rid, rel in list(part.rels.items()):
        if rel.reltype == RT.HYPERLINK and rid not in used:
            del part.rels[rid]
    return changes


def build(template, spec, out_path):
    """Build out_path from template using spec (a dict). Returns the number of blocks written."""
    d = docx.Document(template)
    body = d.element.body
    children = list(body)
    protos = {}
    for role, idx in spec["prototypes"].items():
        if idx is None:
            continue
        if not isinstance(idx, int) or idx < 0 or idx >= len(children):
            raise ValueError(f"Prototype '{role}' points at element {idx}, which doesn't exist in the template.")
        if children[idx].tag == qn("w:sectPr"):
            raise ValueError(f"Prototype '{role}' points at the section settings, not a paragraph or table.")
        protos[role] = copy.deepcopy(children[idx])

    sectpr = body.find(qn("w:sectPr"))
    for child in children:
        if child is not sectpr:
            body.remove(child)

    for n, block in enumerate(spec["blocks"]):
        role = block.get("proto")
        if role not in protos:
            raise ValueError(f"Block {n} uses prototype '{role}', which isn't in the template map.")
        el = copy.deepcopy(protos[role])
        if not block.get("keep"):
            if el.tag == qn("w:p"):
                fill_paragraph(el, block.get("segments", []))
            else:
                plist = block.get("paragraphs")
                if plist is None and "segments" in block:
                    plist = [[s] for s in block["segments"]]
                plist = plist or []
                for i, p in enumerate(paragraphs_in(el)):
                    fill_paragraph(p, plist[i] if i < len(plist) else [])
        if sectpr is not None:
            sectpr.addprevious(el)
        else:
            body.append(el)

    build.last_links = relink(d)
    d.save(out_path)
    return len(spec["blocks"])


RSID_ATTR = re.compile(rb'\sw:rsid\w*="[0-9A-Fa-f]+"')
RSIDS_BLOCK = re.compile(rb"<w:rsids>.*?</w:rsids>", re.S)


W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
STYLE_REF = re.compile(rb'<w:(?:pStyle|rStyle|tblStyle)\s+w:val="([^"]+)"')


def _prune_styles(styles_xml, used_ids):
    """Drop style definitions nothing refers to. Defaults and everything a used style depends on are kept."""
    root = etree.fromstring(styles_xml, parser=SAFE_XML_PARSER)
    w = "{%s}" % W_NS
    styles = {st.get(w + "styleId"): st for st in root.findall(w + "style")}
    keep = set()
    todo = [i for i in used_ids if i in styles] + [i for i, st in styles.items() if st.get(w + "default") in ("1", "true")]
    while todo:
        sid = todo.pop()
        if sid in keep or sid not in styles:
            continue
        keep.add(sid)
        for tag in ("basedOn", "link", "next"):
            ref = styles[sid].find(w + tag)
            if ref is not None and ref.get(w + "val"):
                todo.append(ref.get(w + "val"))
    for sid, st in styles.items():
        if sid not in keep:
            root.remove(st)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def slim(path):
    """Shrink a .docx in place without changing how it looks.

    Removes the preview thumbnail, Word's revision-tracking IDs, the legacy
    stylesWithEffects part and style definitions nothing uses, then re-zips at
    maximum compression. Smaller files are much cheaper to upload.
    Returns (bytes_before, bytes_after). If anything goes wrong the file is left untouched.
    """
    before = os.path.getsize(path)
    tmp = path + ".slim"
    try:
        with zipfile.ZipFile(path) as zin:
            infos = zin.infolist()
            if sum(i.file_size for i in infos) > MAX_ZIP_TOTAL or any(i.file_size > MAX_ZIP_PART for i in infos):
                raise ValueError("Archive exceeds safe uncompressed size limits.")
            names = [i.filename for i in infos]
            parts = {n: zin.read(n) for n in names}
        drop = {n for n in names if n.lower().startswith("docprops/thumbnail") or n == "word/stylesWithEffects.xml"}
        used = set()
        for n, data in parts.items():
            if n.startswith("word/") and n.endswith(".xml") and n not in ("word/styles.xml", "word/stylesWithEffects.xml"):
                used.update(m.decode() for m in STYLE_REF.findall(data))
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zout:
            for name in names:
                if name in drop:
                    continue
                data = parts[name]
                if name == "word/styles.xml":
                    try:
                        data = _prune_styles(data, used)
                    except Exception:
                        pass
                if name.startswith("word/") and name.endswith(".xml"):
                    data = RSID_ATTR.sub(b"", data)
                    if name == "word/settings.xml":
                        data = RSIDS_BLOCK.sub(b"", data)
                elif name == "[Content_Types].xml":
                    data = re.sub(rb'<Override PartName="/word/stylesWithEffects.xml"[^>]*/>', b"", data)
                    data = re.sub(rb'<Override PartName="/docProps/thumbnail[^"]*"[^>]*/>', b"", data)
                elif name.endswith(".rels"):
                    data = re.sub(rb'<Relationship [^>]*(?:stylesWithEffects|thumbnail)[^>]*/>', b"", data)
                zout.writestr(name, data)
        docx.Document(tmp)          # sanity check: still opens
        os.replace(tmp, path)
    except Exception:
        if os.path.exists(tmp):
            os.remove(tmp)
    return before, os.path.getsize(path)


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--slim":
        b, a = slim(sys.argv[2])
        print(json.dumps({"file": sys.argv[2], "bytes_before": b, "bytes_after": a}))
        return
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    template, spec_path, out_path = sys.argv[1:]
    with open(spec_path, encoding="utf-8") as fh:
        spec = json.load(fh)
    try:
        n = build(template, spec, out_path)
    except ValueError as e:
        sys.exit(str(e))
    print(json.dumps({"output": out_path, "blocks": n}))


if __name__ == "__main__":
    main()
