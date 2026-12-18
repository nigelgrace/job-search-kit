#!/usr/bin/env python3
"""Turn the text of the user's CV History doc into structured data, once per run.

Usage:
    python3 parse_cv_history.py CV_HISTORY.txt OUTDIR [--cutoff-years 12] [--today YYYY-MM-DD]

Writes two files into OUTDIR:
    cv_history.json  full structured record with stable IDs (r1 = most recent
                     role, r1b1 = its first bullet, r1b1a1 = that bullet's first
                     alternative wording). Used by make_documents.py.
    cv_digest.txt    compact text version for Claude to read. Refer to bullets
                     by ID from here on instead of retyping them.

Current-CV markers (v0.5): entries on the user's current CV are marked
[current] (bullets, qualification, education and other lines), roles carry
"On current CV" and "Shown on current CV as", skills are split into
"Skills on current CV" and "Other skills", and older wordings of a bullet sit
beneath it as "also:" lines. In the JSON these become on_cv flags, shown_as,
alts, skills_current and skills_other. "current_markers" counts the markers:
0 means the record predates v0.5 and the user's latest CV is needed.

Prints a short JSON summary with any warnings (unparseable dates, untagged
bullets, missing contact details). "escapes_removed" counts Markdown backslashes
taken out of the source: above 0 means the Doc was read with the wrong tool.
"""
import argparse
import datetime
import json
import os
import re
import sys

SECTIONS = ["CONTACT", "PROFILE", "KEY SKILLS", "QUALIFICATIONS", "EDUCATION",
            "CAREER HISTORY", "OTHER", "CONFIRMED DECISIONS"]
MONTHS = {m: i + 1 for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
CONTACT_KEYS = {"full name": "full_name", "name": "full_name", "location": "location", "phone": "phone",
                "email": "email", "linkedin": "linkedin", "other links": "other_links", "current cv": "current_cv"}
ROLE_KEYS = {"role": "title", "title": "title", "job title": "title", "company": "company", "employer": "company",
             "location": "location", "start": "start", "end": "end", "employment type": "type", "type": "type",
             "summary": "summary", "on current cv": "on_cv", "shown on current cv as": "shown_as"}
LABEL = re.compile(r"^\s*([A-Za-z][A-Za-z &/'\-]{1,28}?)\s*:\s*(.*)$")
BULLET = re.compile(r"^\s*[-•*–]\s+(.*)$")
TAGS = re.compile(r"^\s*((?:\[[^\]]{1,30}\]\s*)+)(.*)$")
ALSO = re.compile(r"^\s*also\s*:\s*(.*)$", re.I)
CURRENT_MARK = re.compile(r"^\s*\[current\]\s*", re.I)
MD_ESCAPE = re.compile(r"\\([\\`*_{}\[\]()#+\-.!|=&<>~])")


def yes(v):
    return (v or "").strip().lower() in ("yes", "y", "true")


def split_marker(text):
    """'[current] ACMA | CIMA | 2010' -> (True, 'ACMA | CIMA | 2010')."""
    m = CURRENT_MARK.match(text or "")
    return (True, text[m.end():].strip()) if m else (False, (text or "").strip())


def section_of(line):
    s = re.sub(r"[=#*_]", "", line).strip().upper()
    return s if s in SECTIONS else None


def parse_date(s):
    """Return ('present', None, None), (None, year, month or None) or None if unreadable."""
    s = (s or "").strip()
    if not s:
        return None
    if re.search(r"present|current|now|ongoing|to date", s, re.I):
        return ("present", None, None)
    m = re.search(r"([A-Za-z]{3,9})\.?,?\s+(\d{4})", s)
    if m and m.group(1)[:3].lower() in MONTHS:
        return (None, int(m.group(2)), MONTHS[m.group(1)[:3].lower()])
    m = re.search(r"\b(\d{1,2})[/\-.](\d{4})\b", s)
    if m and 1 <= int(m.group(1)) <= 12:
        return (None, int(m.group(2)), int(m.group(1)))
    m = re.search(r"\b((?:19|20)\d{2})[/\-.](\d{1,2})\b", s)          # ISO style: 2026-03, 2026-03-15
    if m and 1 <= int(m.group(2)) <= 12:
        return (None, int(m.group(1)), int(m.group(2)))
    m = re.search(r"\b(19|20)\d{2}\b", s)
    if m:
        return (None, int(m.group(0)), None)
    return None


def unescape_markdown(text):
    """Undo the backslashes Drive's read tool adds: '\\== OTHER ==' -> '== OTHER =='. Returns (text, count)."""
    return MD_ESCAPE.subn(r"\1", text)


def clean_lines(text):
    for raw in text.replace("\r", "").split("\n"):
        line = raw.strip()
        if not line or line.lower().startswith("help:"):
            continue
        yield line


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("outdir")
    ap.add_argument("--cutoff-years", type=float, default=12)
    ap.add_argument("--today")
    args = ap.parse_args()
    today = datetime.date.fromisoformat(args.today) if args.today else datetime.date.today()

    with open(args.source, encoding="utf-8-sig", errors="replace") as fh:      # -sig drops a byte order mark
        text, escapes_removed = unescape_markdown(fh.read())

    data = {"contact": {}, "profile": "", "profile_earlier": [], "skills": [], "skills_current": [],
            "skills_other": [], "qualifications": [], "qualifications_current": [], "education": [],
            "education_current": [], "roles": [], "other": [], "other_current": [], "decisions": []}
    profile_field = "profile"
    skills_field = "skills"
    stray_also = 0
    warnings = []
    if escapes_removed:
        warnings.append("CV History was read with escaped characters; read it as a plain-text download next time.")
    section = None
    role = None
    in_bullets = False
    last_field = None
    merged_lines = []        # (role title, line) for lines joined onto the bullet above

    def close_role():
        nonlocal role
        if role and (role.get("title") or role.get("company")):
            data["roles"].append(role)
        role = None

    for line in clean_lines(text):
        sec = section_of(line)
        if sec:
            if section == "CAREER HISTORY":
                close_role()
            section, in_bullets, last_field = sec, False, None
            continue
        if section is None:
            continue
        lab = LABEL.match(line)
        bul = BULLET.match(line)

        if section == "CONTACT":
            if lab and lab.group(1).lower() in CONTACT_KEYS:
                key = CONTACT_KEYS[lab.group(1).lower()]
                if key == "current_cv":
                    data["current_cv"] = lab.group(2).strip()
                else:
                    data["contact"][key] = lab.group(2).strip()
        elif section == "PROFILE":
            if lab and lab.group(1).lower() == "profile":
                profile_field, val = "profile", lab.group(2)
            elif lab and lab.group(1).lower() == "earlier profile":
                profile_field, val = "profile_earlier", lab.group(2)
                data["profile_earlier"].append("")
            else:
                val = line
            if val.strip():
                if profile_field == "profile":
                    data["profile"] = (data["profile"] + " " + val.strip()).strip()
                else:
                    data["profile_earlier"][-1] = (data["profile_earlier"][-1] + " " + val.strip()).strip()
        elif section == "KEY SKILLS":
            label = lab.group(1).lower() if lab else ""
            if label in ("skills on current cv", "current skills"):
                skills_field, val = "skills_current", lab.group(2)
            elif label in ("other skills", "older skills"):
                skills_field, val = "skills_other", lab.group(2)
            elif label in ("skills", "key skills"):
                skills_field, val = "skills", lab.group(2)
            else:
                val = bul.group(1) if bul else line
            items = [x.strip() for x in re.split(r"[,;]|\s\|\s", val) if x.strip()]
            if skills_field != "skills":
                data[skills_field].extend(items)
            data["skills"].extend(x for x in items if x not in data["skills"])
        elif section in ("QUALIFICATIONS", "EDUCATION", "OTHER", "CONFIRMED DECISIONS"):
            val = bul.group(1) if bul else line
            key = {"QUALIFICATIONS": "qualifications", "EDUCATION": "education", "OTHER": "other",
                   "CONFIRMED DECISIONS": "decisions"}[section]
            if key == "decisions":
                data[key].append(val.strip())
            else:
                on_cv, text = split_marker(val)
                data[key].append(text)
                if on_cv:
                    data[key + "_current"].append(text)
        elif section == "CAREER HISTORY":
            if lab and lab.group(1).lower() in ("role", "job title") and not bul:
                close_role()
                role = {"title": lab.group(2).strip(), "company": "", "location": "", "start": "", "end": "",
                        "type": "", "summary": "", "on_cv": "", "shown_as": "", "bullets": [], "alts": {}}
                in_bullets, last_field = False, "title"
                continue
            if role is None:
                continue
            if lab and lab.group(1).lower() == "bullets" and not bul:
                in_bullets = True
                if lab.group(2).strip():
                    role["bullets"].append(lab.group(2).strip())
                continue
            body = bul.group(1).strip() if bul else line
            also = ALSO.match(body)
            if also and in_bullets:
                if role["bullets"]:
                    role["alts"].setdefault(len(role["bullets"]) - 1, []).append(also.group(1).strip())
                else:
                    stray_also += 1
                continue
            if bul:
                in_bullets = True
                if bul.group(1).strip():
                    role["bullets"].append(bul.group(1).strip())
                continue
            if lab and lab.group(1).lower() in ROLE_KEYS and not in_bullets:
                last_field = ROLE_KEYS[lab.group(1).lower()]
                role[last_field] = lab.group(2).strip()
                continue
            if in_bullets and role["bullets"]:
                if TAGS.match(line):
                    # Starts with a [tag] but has no "-": almost certainly a new bullet with a missing dash.
                    role["bullets"].append(line)
                else:
                    role["bullets"][-1] += " " + line      # wrapped bullet text
                    merged_lines.append((role["title"], line))
            elif last_field == "summary":
                role["summary"] = (role["summary"] + " " + line).strip()
    if section == "CAREER HISTORY":
        close_role()

    # Dates, ordering and IDs
    for r in data["roles"]:
        r["on_cv"] = yes(r.get("on_cv"))
        shown = (r.get("shown_as") or "").strip().lower()
        r["shown_as"] = "one line" if shown.startswith("one") else ("full" if r["on_cv"] else "")
        s, e = parse_date(r["start"]), parse_date(r["end"])
        r["current"] = bool(e and e[0] == "present")
        r["start_ym"] = [s[1], s[2]] if s and s[0] is None else None
        r["end_ym"] = [e[1], e[2]] if e and e[0] is None else None
        if s is None or s[0] == "present":
            warnings.append(f"Start date unclear for '{r['title']}' at '{r['company']}': '{r['start']}'")
        if e is None:
            warnings.append(f"End date unclear for '{r['title']}' at '{r['company']}': '{r['end']}'")
        if r["current"]:
            r["earlier"] = False
        elif r["end_ym"]:
            ey, em = r["end_ym"][0], r["end_ym"][1] or 12
            months_ago = (today.year - ey) * 12 + (today.month - em)
            r["earlier"] = months_ago > args.cutoff_years * 12
        else:
            r["earlier"] = False

    def sort_key(r):
        end = (9999, 12) if r["current"] else tuple([(r["end_ym"] or [0, 0])[0], (r["end_ym"] or [0, 0])[1] or 12])
        start = tuple([(r["start_ym"] or [0, 0])[0], (r["start_ym"] or [0, 0])[1] or 1])
        return (end, start)

    data["roles"].sort(key=sort_key, reverse=True)
    currents = [r for r in data["roles"] if r["current"]]
    if len(currents) > 1:
        warnings.append("More than one role is marked Present: " + "; ".join(r["title"] for r in currents))

    def tag_split(text):
        m = TAGS.match(text)
        tags = re.findall(r"\[([^\]]+)\]", m.group(1)) if m else []
        body = (m.group(2) if m else text).strip()
        on_cv = any(t.strip().lower() == "current" for t in tags)
        return [t for t in tags if t.strip().lower() != "current"], body, on_cv

    untagged = 0
    for i, r in enumerate(data["roles"], 1):
        r["id"] = f"r{i}"
        parsed = []
        alts = r.pop("alts", {})
        for j, b in enumerate(r["bullets"], 1):
            tags, body, on_cv = tag_split(b)
            if not tags:
                untagged += 1
            entry = {"id": f"r{i}b{j}", "tags": tags, "text": body, "on_cv": on_cv, "alts": []}
            for k, a in enumerate(alts.get(j - 1, []), 1):
                atags, abody, _ = tag_split(a)
                entry["alts"].append({"id": f"r{i}b{j}a{k}", "tags": atags, "text": abody})
            parsed.append(entry)
        r["bullets"] = parsed
        if any(b["on_cv"] for b in parsed) and not r["on_cv"]:
            r["on_cv"] = True             # a role with current bullets is on the current CV
            r["shown_as"] = r["shown_as"] or "full"
    data["current_markers"] = (sum(1 for r in data["roles"] for b in r["bullets"] if b["on_cv"])
                               + sum(1 for r in data["roles"] if r["on_cv"]) + len(data["skills_current"])
                               + len(data["qualifications_current"]) + len(data["education_current"])
                               + len(data["other_current"]))
    if stray_also:
        warnings.append(f"{stray_also} 'also:' line(s) came before any bullet and were ignored.")
    if data["current_markers"] == 0:
        warnings.append("No current-CV markers: ask the user for their latest CV and mark it before doing anything else.")
    if merged_lines:
        roles_hit = sorted({t for t, _ in merged_lines})
        warnings.append(f"{len(merged_lines)} line(s) without a '-' were joined onto the bullet above "
                        f"(in: {', '.join(roles_hit)}). If any was meant as a separate bullet, add a '-' in CV History. "
                        f"First: '{merged_lines[0][1][:50]}'")
    if untagged:
        warnings.append(f"{untagged} bullet(s) have no theme tag (still usable).")
    if not data["contact"].get("full_name"):
        warnings.append("Full name is missing from CONTACT.")
    for key, label in (("email", "Email"), ("phone", "Phone")):
        if not data["contact"].get(key):
            warnings.append(f"{label} is missing from CONTACT (employers need it to reach you).")
    if not data["roles"]:
        warnings.append("No roles found in CAREER HISTORY.")

    os.makedirs(args.outdir, exist_ok=True)
    with open(os.path.join(args.outdir, "cv_history.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)

    c = data["contact"]
    marked = data["current_markers"] > 0

    def tags(b):
        return "".join("[" + t + "]" for t in b["tags"])

    def listed(key):
        cur = data.get(key + "_current") or []
        if not marked:
            return "; ".join(data[key])
        older = [x for x in data[key] if x not in cur]
        return "; ".join(cur) + (f"  (not on current CV: {'; '.join(older)})" if older else "")

    lines = [f"NAME: {c.get('full_name', '')} | {c.get('location', '')}"]
    if marked:
        lines.append(f"CURRENT CV: {data.get('current_cv', '(not named)')}")
    else:
        lines.append("CURRENT CV: NO MARKERS. Get the user's latest CV and mark it before doing anything else.")
    lines.append(f"PROFILE: {data['profile']}")
    for p in data["profile_earlier"]:
        lines.append(f"EARLIER PROFILE: {p}")
    if marked:
        lines.append(f"SKILLS ON CURRENT CV: {', '.join(data['skills_current'])}")
        if data["skills_other"]:
            lines.append(f"OTHER SKILLS (not on current CV): {', '.join(data['skills_other'])}")
    else:
        lines.append(f"SKILLS: {', '.join(data['skills'])}")
    lines.append(f"QUALIFICATIONS: {listed('qualifications')}")
    lines.append(f"EDUCATION: {listed('education')}")
    if data["other"]:
        lines.append(f"OTHER: {listed('other')}")
    lines.append("ROLES (newest first; cite bullets by ID):")
    for r in data["roles"]:
        flag = " [in this job now]" if r["current"] else (" [earlier career]" if r["earlier"] else "")
        cv = (f" | on current CV: {r['shown_as']}" if r["on_cv"] else " | NOT on current CV") if marked else ""
        lines.append(f"{r['id']} | {r['title']} | {r['company']} | {r['location']} | {r['start']} to {r['end']} | "
                     f"{r['type']}{flag}{cv}")
        if r["summary"]:
            lines.append(f"  summary: {r['summary']}")
        older = [b for b in r["bullets"] if marked and not b["on_cv"]]
        for b in r["bullets"]:
            if b in older:
                continue
            lines.append(f"  {b['id']} {tags(b)} {b['text']}")
            for a in b["alts"]:
                lines.append(f"      also {a['id']}: {a['text']}")
        if older:
            lines.append("  not on current CV:")
            for b in older:
                lines.append(f"    {b['id']} {tags(b)} {b['text']}")
                for a in b["alts"]:
                    lines.append(f"      also {a['id']}: {a['text']}")
    with open(os.path.join(args.outdir, "cv_digest.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    print(json.dumps({"roles": len(data["roles"]),
                      "bullets": sum(len(r["bullets"]) for r in data["roles"]),
                      "earlier_career_roles": [r["id"] for r in data["roles"] if r["earlier"]],
                      "current_markers": data["current_markers"],
                      "current_cv_bullets": sum(1 for r in data["roles"] for b in r["bullets"] if b["on_cv"]),
                      "skills": len(data["skills"]), "escapes_removed": escapes_removed, "warnings": warnings}, ensure_ascii=False))


if __name__ == "__main__":
    main()
