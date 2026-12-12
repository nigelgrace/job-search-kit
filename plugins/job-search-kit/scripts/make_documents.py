#!/usr/bin/env python3
"""Build every CV and cover letter for a run in ONE call.

Claude decides the content (which bullets, any reworded lines, the letter
text); this script does everything mechanical: lays the content out in the
user's own template, fits the CV to the page limit by trimming the
lowest-priority content, checks the result, shrinks the files and (if asked)
writes upload-ready copies. No rebuild loops are needed from Claude.

Usage:
    python3 make_documents.py --workdir W --jobs W/jobs.json [options]
    python3 make_documents.py --workdir W --sample            # setup test build

W must contain: cv_history.json (from parse_cv_history.py), cv_template.docx,
cv_map.json and, for letters, letter_template.docx and letter_map.json.

Options:
    --outdir DIR        default W/out
    --target-pages N    ideal CV length (default 2)
    --max-pages N       hard limit, used only for jobs with "allow_max_pages": true (default 3)
    --pdf               also keep a PDF of each document
    --b64               also write DIR/upload/<file>.b64 for uploading
    --preview MODE      first (default) | flagged | all | none - which documents get a page-1 PNG

jobs.json
{
 "jobs": [
  {"id": "job1",
   "cv": {
     "filename": "Full Name CV - Job Title - Company",
     "profile": "Tailored profile text.",
     "profile_short": "Optional shorter version, used only if space runs out.",
     "skills": ["most relevant first", "..."],
     "roles": [
       {"id": "r1", "summary": false,
        "bullets": ["r1b3",                                   # unchanged bullet, by ID
                    {"id": "r1b1", "p": 1},                    # p: 1 keep if at all possible, 2 normal (default), 3 drop first
                    {"id": "r1b5", "text": "Reworded line.", "p": 3}]}
     ],
     "earlier": ["r6", "r7"],          # optional; defaults to roles flagged earlier career and not listed above
     "allow_max_pages": false,         # true only when the extra content is strongly relevant
     "include_other": false
   },
   "ats_terms": [{"term": "FP&A", "forms": ["financial planning and analysis"], "essential": true}],
                                       # optional: the advert's key terms; turns on the ATS coverage report
   "letter": {
     "filename": "Full Name Cover Letter - Job Title - Company",
     "date": "10 November 2026",
     "recipient": ["Hiring Manager", "Company Ltd", "Town"],
     "greeting": "Dear Hiring Manager,",
     "body": ["Paragraph.", {"bullets": ["First.", "Second.", "Third."]}, "Paragraph."],
     "closing": "Yours sincerely,",
     "allowed_numbers": []             # numbers legitimately in the letter but not in CV History (e.g. a job reference)
   }}
 ]
}
Roles are always laid out newest first, whatever order they are listed in.

FULL MODE (v0.5, the default for tailoring): the CV is the user's whole current CV (every entry
marked [current] in CV History, in its order and presentation), with only the wording tweaked.
  "cv": {"mode": "full",
         "filename": "...",
         "profile": "Reworded profile (optional; default: the current profile).",
         "skills_order": ["Power BI", "FP&A", ...],     # optional: the current skills, reordered
         "rewordings": {"r1b2": "Reworded bullet."},    # same fact, new wording; numbers must come from
                                                        # that bullet's own wordings (text or "also" lines)
         "moves": {"r1": ["r1b4", "r1b3"]},            # up to 2 per role, put first in that role
         "include": ["r1b5", "SQL"],                    # older-only bullets or skills the USER asked for
         "current_pages": 2}                            # optional; default from CV History or --max-pages
No trimming: the script reports the page count, and "longer_than_current_cv" if it grew.

Output: one JSON summary on stdout. For each document: file, bytes, pages,
what was trimmed, "issues" (things to fix) and "needs_visual_check".
"""
import argparse
import base64
import copy
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_docx as engine  # noqa: E402

import docx  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402

MONTH_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTH_FULL = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
              "October", "November", "December"]
PH = re.compile(r"\{(\w+)\}")
COND = re.compile(r"\{\?(\w+):([^}]*)\}")
MIN_BULLETS = 2

FALLBACK = {"profile_text": "body", "skills_line": "body", "qualification_line": "body",
            "education_line": "qualification_line", "other_line": "qualification_line",
            "earlier_career_line": "body", "role_subline": "body", "contact": "body", "body": "profile_text",
            "date": "body", "recipient_line": "body", "greeting": "body", "closing": "body", "signature": "body"}

DEFAULT_HEADER = [{"proto": "name", "segments": ["{full_name}"]},
                  {"proto": "contact", "segments": ["{location} | {phone} | {email} | {linkedin}"]}]
DEFAULT_CV_LAYOUT = {
    "header": DEFAULT_HEADER,
    "heading": [{"proto": "section_heading", "segments": ["{heading}"]}],
    "profile": [{"proto": "profile_text", "segments": ["{text}"]}],
    "skills": {"mode": "line", "proto": "skills_line", "separator": " | "},
    "role": [{"proto": "role_header", "segments": ["{title}", ", {company}", "{dates}"]},
             {"proto": "role_subline", "segments": ["{summary}"], "optional": True}],
    "bullet": [{"proto": "bullet", "segments": ["{text}"]}],
    "after_role": [],
    "earlier": [{"proto": "earlier_career_line", "segments": ["{title}, {company} ({years})"]}],
    "qualification": [{"proto": "qualification_line", "segments": ["{text}"]}],
    "education": [{"proto": "education_line", "segments": ["{text}"]}],
    "other": [{"proto": "other_line", "segments": ["{text}"]}],
    "footer": [],
}
DEFAULT_CV_ORDER = ["profile", "skills", "experience", "earlier", "qualifications", "education", "other"]
DEFAULT_CV_NAMES = {"profile": "PROFILE", "skills": "KEY SKILLS", "experience": "CAREER HISTORY",
                    "earlier": "EARLIER CAREER", "qualifications": "QUALIFICATIONS", "education": "EDUCATION",
                    "other": "ADDITIONAL INFORMATION"}
DEFAULT_LETTER_LAYOUT = {
    "header": DEFAULT_HEADER,
    "date": [{"proto": "date", "segments": ["{text}"]}],
    "recipient": [{"proto": "recipient_line", "segments": ["{text}"]}],
    "greeting": [{"proto": "greeting", "segments": ["{text}"]}],
    "paragraph": [{"proto": "body", "segments": ["{text}"]}],
    "bullet": [{"proto": "bullet", "segments": ["{text}"]}],
    "closing": [{"proto": "closing", "segments": ["{text}"]}],
    "signature": [{"proto": "signature", "segments": ["{text}"]}],
    "gap": [{"proto": "spacer", "keep": True}],
    "gap_after": ["header", "date", "recipient", "greeting", "closing"],
    "gap_between_paragraphs": False,
    "signature_gaps": 1,
}

BANNED = ["delve", "delves", "delving", "spearhead", "spearheaded", "spearheading", "testament", "tapestry", "game-changer", "game changer", "thrilled", "pivotal",
          "fast-paced world", "driving accountability", "actionable insight", "useful insight",
          "relational capability", "financial stewardship", "partner with", "partnering with", "makes it happen",
          "exactly", "perfect fit", "i fit well with this", "leverag"]
ING_OK = {"during", "bring", "nothing", "everything", "something", "anything", "king", "spring", "string",
          "thing", "evening", "morning", "according", "regarding", "following", "being", "notwithstanding"}
# An "-ing" opener only counts when a comma closes the opening phrase ("Leading a team of 8, I ...").
# Gerund subjects ("Forecasting is ...", "Managing cash is ...") have no comma and are allowed.
ING_OPENER = re.compile(r"(?:^|[.!?]\s+|\n)([A-Z][a-z]+ing)\b[^.!?\n,]{0,90},")


# ---------- formatting helpers ----------

def fill(fmt, values):
    """Substitute {placeholders}; when a value is empty, also drop the separator text next to it.

    "{?name:text}" outputs text only when name has a value, e.g. "{?linkedin: | }" for a separator
    that sits in its own formatting group between two links.
    """
    fmt = COND.sub(lambda m: m.group(2) if str(values.get(m.group(1), "") or "").strip() else "", fmt)
    parts = PH.split(fmt)
    n = (len(parts) - 1) // 2
    if n == 0:
        return fmt
    lead = parts[0]                  # text before the first placeholder, e.g. the ", " in ", {company}"
    result, pending, emitted = "", "", False
    for k in range(n):
        name, after = parts[1 + 2 * k], parts[2 + 2 * k]
        val = str(values.get(name, "") or "").strip()
        last = k == n - 1
        if val:
            result += (pending if emitted else lead) + val
            emitted = True
            pending = after
        elif emitted:
            pending = "" if last else after
        else:
            pending = ""
    return (result + pending) if emitted else ""


def fmt_date(ym, pattern):
    if not ym or not ym[0]:
        return ""
    y, m = ym
    if not m:
        return str(y)
    out = pattern.replace("Month", "\0F").replace("Mon", "\0A").replace("MM", f"{m:02d}").replace("YYYY", str(y))
    return out.replace("\0F", MONTH_FULL[m - 1]).replace("\0A", MONTH_ABBR[m - 1])


def role_values(role, mp):
    pattern = mp.get("date_format", "Mon YYYY")
    sep = mp.get("date_separator", " – ")
    present = mp.get("present_word", "Present")
    start = fmt_date(role.get("start_ym"), pattern) or role.get("start", "")
    end = present if role.get("current") else (fmt_date(role.get("end_ym"), pattern) or role.get("end", ""))
    dates = sep.join(x for x in (start, end) if x)
    sy = str(role["start_ym"][0]) if role.get("start_ym") else ""
    ey = present if role.get("current") else (str(role["end_ym"][0]) if role.get("end_ym") else "")
    ysep = mp.get("years_separator", "–")
    years = sy if sy == ey else ysep.join(x for x in (sy, ey) if x)
    return {"title": role.get("title", ""), "company": role.get("company", ""), "location": role.get("location", ""),
            "type": role.get("type", ""), "summary": role.get("summary", ""), "start": start, "end": end,
            "dates": dates, "years": years}


class Renderer:
    def __init__(self, mp, warnings):
        self.protos = {k: v for k, v in (mp.get("prototypes") or {}).items() if isinstance(v, int)}
        self.warnings = warnings

    def resolve(self, name, quiet=False):
        seen = set()
        while name and name not in self.protos and name not in seen:
            seen.add(name)
            name = FALLBACK.get(name)
        if name in self.protos:
            return name
        return None

    def render(self, templates, values):
        blocks = []
        for t in templates or []:
            proto = self.resolve(t.get("proto"))
            if proto is None:
                if t.get("proto") != "spacer" and not t.get("optional"):
                    w = f"The template map has no '{t.get('proto')}' element, so that part was left out."
                    if w not in self.warnings:
                        self.warnings.append(w)
                continue
            if t.get("keep"):
                blocks.append({"proto": proto, "keep": True})
            elif "paragraphs" in t:
                paras = [[fill(s, values) for s in segs] for segs in t["paragraphs"]]
                if t.get("optional") and not any(s for p in paras for s in p):
                    continue
                blocks.append({"proto": proto, "paragraphs": paras})
            else:
                segs = [fill(s, values) for s in t.get("segments", [])]
                if t.get("optional") and not any(segs):
                    continue
                while segs and not segs[-1]:
                    segs.pop()
                blocks.append({"proto": proto, "segments": segs})
        return blocks


def contact_values(history):
    c = dict(history.get("contact") or {})
    for k in ("full_name", "location", "phone", "email", "linkedin", "other_links"):
        c.setdefault(k, "")
    return c


# ---------- CV ----------

def normalise_cv(sel, history):
    roles_by_id = {r["id"]: r for r in history["roles"]}
    order = [r["id"] for r in history["roles"]]
    problems = []
    roles = []
    listed = set()
    for rs in sel.get("roles") or []:
        rid = rs.get("id")
        if rid not in roles_by_id:
            problems.append(f"Role '{rid}' isn't in CV History.")
            continue
        listed.add(rid)
        src = roles_by_id[rid]
        src_b = {b["id"]: b for b in src["bullets"]}
        chosen = rs.get("bullets")
        if chosen is None:
            chosen = [b["id"] for b in src["bullets"]]
        bullets = []
        for b in chosen:
            if isinstance(b, str):
                b = {"id": b}
            bid = b.get("id")
            if bid not in src_b:
                problems.append(f"Bullet '{bid}' isn't in role {rid} of CV History, so it was left out.")
                continue
            bullets.append({"id": bid, "text": (b.get("text") or src_b[bid]["text"]).strip(),
                            "reworded": bool(b.get("text")), "p": int(b.get("p", 2))})
        summary = rs.get("summary", False)
        roles.append({"id": rid, "bullets": bullets,
                      "summary": (src.get("summary", "") if summary is True else (summary or ""))})
    roles.sort(key=lambda r: order.index(r["id"]))
    earlier = sel.get("earlier")
    if earlier is None:
        earlier = [r["id"] for r in history["roles"] if r.get("earlier") and r["id"] not in listed]
    earlier = [e for e in earlier if e in roles_by_id and e not in listed]
    earlier.sort(key=lambda e: order.index(e))
    return {"profile": (sel.get("profile") or history.get("profile") or "").strip(),
            "profile_short": (sel.get("profile_short") or "").strip(),
            "skills": list(sel.get("skills") or history.get("skills") or []),
            "roles": roles, "earlier": earlier,
            "include_other": bool(sel.get("include_other")) and bool(history.get("other"))}, problems


def current_pages(history, sel, args):
    if sel.get("current_pages"):
        return int(sel["current_pages"])
    m = re.search(r"(\d+)\s*pages?", history.get("current_cv") or "", re.I)
    return int(m.group(1)) if m else args.max_pages


def normalise_full(sel, history):
    """The whole current CV, with the requested rewordings, moves and inclusions applied."""
    problems = []
    roles_by_id = {r["id"]: r for r in history["roles"]}
    bullet_role = {b["id"]: r["id"] for r in history["roles"] for b in r["bullets"]}
    bullets_by_id = {b["id"]: b for r in history["roles"] for b in r["bullets"]}
    include = [str(x) for x in (sel.get("include") or [])]
    include_bullets = {x for x in include if x in bullets_by_id}
    rewordings = dict(sel.get("rewordings") or {})
    moves = dict(sel.get("moves") or {})

    for bid in rewordings:
        if bid not in bullets_by_id:
            problems.append(f"unknown_bullet: rewording for '{bid}', which isn't in CV History")
        elif not bullets_by_id[bid]["on_cv"] and bid not in include_bullets:
            problems.append(f"older_content_used: '{bid}' isn't on the current CV and wasn't asked for")
    roles = []
    for r in history["roles"]:
        if not r.get("on_cv") or r.get("shown_as") == "one line":
            continue
        chosen = [b for b in r["bullets"] if b["on_cv"] or b["id"] in include_bullets]
        mv = [m for m in (moves.get(r["id"]) or []) if m in {b["id"] for b in chosen}]
        if len(moves.get(r["id"]) or []) > 2:
            problems.append(f"too_many_moves: {len(moves[r['id']])} bullets moved to the top of {r['id']}; "
                            f"the limit is 2")
            mv = mv[:2]
        ordered = [b for m in mv for b in chosen if b["id"] == m] + [b for b in chosen if b["id"] not in mv]
        out = []
        for b in ordered:
            text = (rewordings.get(b["id"]) or b["text"]).strip()
            out.append({"id": b["id"], "text": text, "reworded": b["id"] in rewordings, "p": 1,
                        "original": b["text"], "alts": [a["text"] for a in b["alts"]]})
        roles.append({"id": r["id"], "bullets": out, "summary": r.get("summary", "") if r.get("summary") else ""})
    # roles the user asked to include that aren't on the current CV
    for x in include:
        if x in roles_by_id and not roles_by_id[x].get("on_cv"):
            r = roles_by_id[x]
            roles.append({"id": x, "summary": r.get("summary", ""), "bullets": [
                {"id": b["id"], "text": (rewordings.get(b["id"]) or b["text"]).strip(), "reworded": b["id"] in rewordings,
                 "p": 1, "original": b["text"], "alts": [a["text"] for a in b["alts"]]} for b in r["bullets"]]})
    order = [r["id"] for r in history["roles"]]
    roles.sort(key=lambda r: order.index(r["id"]))
    earlier = [r["id"] for r in history["roles"] if r.get("on_cv") and r.get("shown_as") == "one line"]

    current_skills = list(history.get("skills_current") or [])
    extra_skills = [x for x in include if x in (history.get("skills") or []) and x not in current_skills]
    wanted = list(sel.get("skills_order") or current_skills)
    allowed = set(current_skills) | set(extra_skills)
    for sk in wanted:
        if sk not in allowed:
            problems.append(f"older_content_used: skill '{sk}' isn't on the current CV and wasn't asked for")
    skills = [sk for sk in wanted if sk in allowed]
    skills += [sk for sk in current_skills + extra_skills if sk not in skills]   # nothing is dropped

    def keep(key):
        cur = list(history.get(key + "_current") or [])
        cur += [x for x in include if x in (history.get(key) or []) and x not in cur]
        return [x for x in history.get(key) or [] if x in cur]

    return {"profile": (sel.get("profile") or history.get("profile") or "").strip(), "profile_short": "",
            "skills": skills, "roles": roles, "earlier": earlier,
            "qualifications": keep("qualifications"), "education": keep("education"), "other": keep("other"),
            "include_other": bool(keep("other")), "full": True}, problems


def full_mode_checks(n, history):
    """Truthfulness for full mode: each rewording may only use numbers from that bullet's own wordings."""
    issues = []
    for r in n["roles"]:
        for b in r["bullets"]:
            if not b["reworded"]:
                continue
            own = numbers(" ".join([b["original"]] + b["alts"]), words=True)
            extra = {x for x in numbers(b["text"]) if x and x not in own}
            if extra:
                issues.append(f"number_not_in_this_bullet: {b['id']} reworded text has {sorted(extra)}, which its "
                              f"own wordings in CV History don't contain")
    cur = numbers(current_cv_text(history), words=True)
    extra = {x for x in numbers(n["profile"]) if x and x not in cur}
    if extra:
        issues.append(f"number_not_on_current_cv: profile has {sorted(extra)}")
    return issues


def current_cv_text(history):
    """Everything on the user's current CV (plus older wordings of current bullets). Falls back to the
    whole record when there are no current-CV markers."""
    if not history.get("current_markers"):
        return history_text(history)
    parts = [history.get("profile", ""), " ".join(history.get("skills_current") or []),
             " ".join(history.get("qualifications_current") or []), " ".join(history.get("education_current") or []),
             " ".join(history.get("other_current") or [])]
    for r in history["roles"]:
        if not r.get("on_cv"):
            continue
        parts += [r.get("title", ""), r.get("company", ""), r.get("location", ""), r.get("start", ""),
                  r.get("end", ""), r.get("summary", "")]
        for b in r["bullets"]:
            if b.get("on_cv"):
                parts += [b["text"]] + [a["text"] for a in b.get("alts", [])]
    return " ".join(parts)


# ---------- ATS key terms ----------

def normalise_terms(raw):
    """[{"term", "forms", "essential"}] -> list of dicts with a compiled pattern matching any form."""
    out = []
    for t in raw or []:
        if isinstance(t, str):
            t = {"term": t}
        forms = [t.get("term", "")] + list(t.get("forms") or [])
        forms = [f.strip() for f in forms if f and f.strip()]
        if not forms:
            continue
        alts = []
        for f in sorted(set(forms), key=len, reverse=True):
            esc = r"[\s-]+".join(re.escape(w) for w in f.split())
            plural = r"(?:s|es)?" if f[-1].isalpha() else ""
            alts.append(esc + plural)
        out.append({"term": forms[0], "forms": forms, "essential": bool(t.get("essential")),
                    "re": re.compile(r"(?<!\w)(?:" + "|".join(alts) + r")(?!\w)", re.I)})
    return out


def carried(text, terms):
    """Indexes of the terms that appear (in any form) in text."""
    return {i for i, t in enumerate(terms) if text and t["re"].search(text)}


def drop_ops(n, terms=None):
    """The order in which content may be dropped to fit the page, least valuable first.

    Within each priority level, bullets whose key terms are also covered elsewhere go first, so
    trimming never removes the only place an ATS key term appears unless nothing else can go.
    """
    terms = terms or []
    ops = []
    counts = {r["id"]: len(r["bullets"]) for r in n["roles"]}
    gone = set()
    gone_skills = set()
    bullet_terms = {b["id"]: carried(b["text"], terms) for r in n["roles"] for b in r["bullets"]}
    profile_terms = carried(n["profile"], terms) & (carried(n["profile_short"], terms) if n["profile_short"] else
                                                    carried(n["profile"], terms))
    skill_terms = {s: carried(s, terms) for s in n["skills"]}

    def covered_elsewhere(term_ids, skip_bullet=None, skip_skill=None):
        for t in term_ids:
            if t in profile_terms:
                continue
            if any(t in ts for bid, ts in bullet_terms.items() if bid not in gone and bid != skip_bullet):
                continue
            if any(t in ts for sk, ts in skill_terms.items() if sk not in gone_skills and sk != skip_skill):
                continue
            return False
        return True

    def bullet_pass(level, safe_only):
        changed = True
        while changed:
            changed = False
            for r in reversed(n["roles"]):          # oldest role first
                if counts[r["id"]] <= MIN_BULLETS:
                    continue
                for b in reversed(r["bullets"]):
                    if b["p"] != level or b["id"] in gone:
                        continue
                    if safe_only and not covered_elsewhere(bullet_terms[b["id"]], skip_bullet=b["id"]):
                        continue
                    ops.append(("bullet", b["id"]))
                    gone.add(b["id"])
                    counts[r["id"]] -= 1
                    changed = True
                    break

    def level(lv):
        bullet_pass(lv, safe_only=True)
        bullet_pass(lv, safe_only=False)

    level(3)
    level(2)
    floor = max(6, math.ceil(len(n["skills"]) * 0.6))
    for sk in reversed(n["skills"]):
        if len(n["skills"]) - len(gone_skills) <= floor:
            break
        if covered_elsewhere(skill_terms[sk], skip_skill=sk):
            ops.append(("skill", sk))
            gone_skills.add(sk)
    if n["profile_short"]:
        ops.append(("profile", None))
    if n["include_other"]:
        ops.append(("other", None))
    level(1)
    return ops


def apply_ops(n, ops):
    out = copy.deepcopy(n)
    drop = {x for kind, x in ops if kind == "bullet"}
    for r in out["roles"]:
        r["bullets"] = [b for b in r["bullets"] if b["id"] not in drop]
    drop_sk = {x for kind, x in ops if kind == "skill"}
    if drop_sk:
        out["skills"] = [s for s in out["skills"] if s not in drop_sk]
    if any(kind == "profile" for kind, _ in ops):
        out["profile"] = out["profile_short"]
    if any(kind == "other" for kind, _ in ops):
        out["include_other"] = False
    return out


def assemble_cv(n, history, mp, warnings):
    layout = dict(DEFAULT_CV_LAYOUT)
    layout.update(mp.get("layout") or {})
    names = dict(DEFAULT_CV_NAMES)
    names.update(mp.get("section_names") or {})
    order = mp.get("section_order") or DEFAULT_CV_ORDER
    R = Renderer(mp, warnings)
    roles_by_id = {r["id"]: r for r in history["roles"]}
    blocks = R.render(layout["header"], contact_values(history))
    headings = []

    def heading(key):
        headings.append(names.get(key, key))
        return R.render(layout["heading"], {"heading": names.get(key, key)})

    def lines(key, items):
        out = []
        for item in items:
            parts = [p.strip() for p in item.split("|")]
            vals = {"text": ", ".join(p for p in parts if p), "name": parts[0] if parts else "",
                    "body": parts[1] if len(parts) > 1 else "", "year": parts[2] if len(parts) > 2 else ""}
            out += R.render(layout[key], vals)
        return out

    for key in order:
        if key == "profile" and n["profile"]:
            blocks += heading(key)
            for para in [p for p in re.split(r"\n\s*\n", n["profile"]) if p.strip()]:
                blocks += R.render(layout["profile"], {"text": para.strip()})
        elif key == "skills" and n["skills"]:
            blocks += heading(key)
            sk = layout["skills"]
            mode, proto = sk.get("mode", "line"), sk.get("proto", "skills_line")
            sep = sk.get("separator", " | ")
            if mode == "bullets":
                for s in n["skills"]:
                    blocks += R.render([{"proto": proto, "segments": ["{text}"]}], {"text": s})
            elif mode in ("lines", "table"):
                per = max(1, int(sk.get("per_line") or sk.get("per_row") or 3))
                for i in range(0, len(n["skills"]), per):
                    chunk = n["skills"][i:i + per]
                    if mode == "lines":
                        blocks += R.render([{"proto": proto, "segments": ["{text}"]}], {"text": sep.join(chunk)})
                    else:
                        p = R.resolve(proto)
                        if p:
                            blocks.append({"proto": p, "paragraphs": [[c] for c in chunk]})
            else:
                blocks += R.render([{"proto": proto, "segments": ["{text}"]}], {"text": sep.join(n["skills"])})
        elif key == "experience" and n["roles"]:
            blocks += heading(key)
            for i, r in enumerate(n["roles"]):
                vals = role_values(roles_by_id[r["id"]], mp)
                vals["summary"] = r["summary"]
                blocks += R.render(layout["role"], vals)
                for b in r["bullets"]:
                    blocks += R.render(layout["bullet"], {"text": b["text"]})
                if i < len(n["roles"]) - 1 or layout.get("after_last_role"):
                    blocks += R.render(layout["after_role"], {})
        elif key == "earlier" and n["earlier"]:
            blocks += heading(key)
            for rid in n["earlier"]:
                blocks += R.render(layout["earlier"], role_values(roles_by_id[rid], mp))
        elif key == "qualifications" and n.get("qualifications", history.get("qualifications")):
            blocks += heading(key)
            blocks += lines("qualification", n.get("qualifications", history.get("qualifications")))
        elif key == "education" and n.get("education", history.get("education")):
            blocks += heading(key)
            blocks += lines("education", n.get("education", history.get("education")))
        elif key == "other" and n["include_other"]:
            blocks += heading(key)
            blocks += lines("other", n.get("other", history.get("other")))
    blocks += R.render(layout["footer"], contact_values(history))
    return {"prototypes": R.protos, "blocks": blocks}, headings


# ---------- letter ----------

def assemble_letter(let, history, mp, warnings):
    layout = dict(DEFAULT_LETTER_LAYOUT)
    layout.update(mp.get("layout") or {})
    R = Renderer(mp, warnings)
    gap_after = set(layout.get("gap_after") or [])
    gap = lambda key: R.render(layout["gap"], {}) if key in gap_after else []  # noqa: E731
    c = contact_values(history)
    blocks = R.render(layout["header"], c) + gap("header")
    if let.get("date"):
        blocks += R.render(layout["date"], {"text": let["date"]}) + gap("date")
    rec = [x for x in (let.get("recipient") or []) if x and x.strip()]
    for line in rec:
        blocks += R.render(layout["recipient"], {"text": line})
    if rec:
        blocks += gap("recipient")
    blocks += R.render(layout["greeting"], {"text": let.get("greeting") or "Dear Hiring Manager,"}) + gap("greeting")
    body = let.get("body") or []
    for i, item in enumerate(body):
        if isinstance(item, dict):
            for b in item.get("bullets") or []:
                blocks += R.render(layout["bullet"], {"text": b})
        else:
            blocks += R.render(layout["paragraph"], {"text": item})
        if layout.get("gap_between_paragraphs") and i < len(body) - 1:
            blocks += R.render(layout["gap"], {})
    if layout.get("gap_between_paragraphs"):
        blocks += R.render(layout["gap"], {})
    blocks += R.render(layout["closing"], {"text": let.get("closing") or "Yours sincerely,"}) + gap("closing")
    for _ in range(int(layout.get("signature_gaps", 1)) - (1 if "closing" in gap_after else 0)):
        blocks += R.render(layout["gap"], {})
    blocks += R.render(layout["signature"], {"text": let.get("signature") or c["full_name"]})
    return {"prototypes": R.protos, "blocks": blocks}


# ---------- checks ----------

NUM = re.compile(r"\d[\d,]*(?:\.\d+)?\s?(?:%|per ?cent|k\b|m\b|bn\b|million|billion|thousand)?", re.I)
SUFFIX = {"million": "m", "billion": "bn", "thousand": "k", "percent": "%", "per cent": "%"}
WORD_NUMS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7",
             "eight": "8", "nine": "9", "ten": "10", "eleven": "11", "twelve": "12"}
WORD_NUM_RE = re.compile(r"\b(" + "|".join(WORD_NUMS) + r")\b", re.I)


def numbers(text, words=False):
    """Numbers in text, normalised ("£120,000" -> "120000", "3 per cent" -> "3%", "£2 million" -> "2m").

    words=True also counts number words ("two sites" -> "2"). Use it only for the CV History side, so
    "two sites" in the record allows "2 sites" in a CV, while ordinary prose such as "one of the few"
    in a letter is never mistaken for a number that needs checking.
    """
    out = set()
    for m in NUM.finditer(text or ""):
        tok = re.sub(r"[,\s]", "", m.group(0).lower()).rstrip(".")
        for long, short in SUFFIX.items():
            tok = tok.replace(long.replace(" ", ""), short)
        out.add(tok)
    if words:
        for m in WORD_NUM_RE.finditer(text or ""):
            out.add(WORD_NUMS[m.group(1).lower()])
    return out


def history_text(history):
    parts = [history.get("profile", ""), " ".join(history.get("skills", [])),
             " ".join(history.get("qualifications", [])), " ".join(history.get("education", [])),
             " ".join(history.get("other", []))]
    for r in history["roles"]:
        parts += [r.get("title", ""), r.get("company", ""), r.get("location", ""), r.get("start", ""),
                  r.get("end", ""), r.get("summary", "")]
        parts += [b["text"] for b in r["bullets"]]
    return " ".join(parts)


def doc_paragraphs(path):
    d = docx.Document(path)
    out = []
    for p in d.element.body.iter(qn("w:p")):
        text = "".join(t.text or "" for t in p.iter(qn("w:t")))
        ppr = p.find(qn("w:pPr"))
        listy = ppr is not None and ppr.find(qn("w:numPr")) is not None
        out.append((text, listy))
    return out


def structural_issues(path):
    issues = []
    paras = doc_paragraphs(path)
    if any(listy and not text.strip() for text, listy in paras):
        issues.append("empty_bullet: a bullet came out blank")
    for text, _ in paras:
        if re.search(r"\{\??[a-z_]+[:}]", text):
            issues.append(f"unfilled_placeholder: '{text[:60]}'")
        if re.match(r"^\s*\[[^\]]{1,30}\]", text):
            issues.append(f"leftover_theme_tag: '{text[:60]}'")
    return issues, paras


def cv_truth_issues(n, history, terms=None):
    issues = []
    all_nums = numbers(history_text(history), words=True)
    hist_lower = history_text(history).lower()
    roles_by_id = {r["id"]: r for r in history["roles"]}
    full = bool(n.get("full"))          # full mode has its own, stricter number checks
    for r in ([] if full else n["roles"]):
        src = roles_by_id[r["id"]]
        role_nums = numbers(" ".join([src.get("summary", "")] + [b["text"] for b in src["bullets"]]), words=True)
        for b in r["bullets"]:
            if b["reworded"]:
                extra = {x for x in numbers(b["text"]) if x and x not in role_nums}
                if extra:
                    issues.append(f"number_not_in_cv_history: {b['id']} reworded text has {sorted(extra)} which the "
                                  f"role's record doesn't contain")
    extra = set() if full else {x for x in numbers(n["profile"]) if x and x not in all_nums}
    if extra:
        issues.append(f"number_not_in_cv_history: profile has {sorted(extra)}")
    known_skills = {k.strip().lower() for k in history.get("skills", []) if k.strip()}
    def in_record(text):
        tl = text.strip().lower()
        return tl in known_skills or bool(re.search(r"(?<!\w)" + re.escape(tl) + r"(?!\w)", hist_lower))

    for s in n["skills"]:
        if not s.strip() or in_record(s):
            continue
        # A spelled-out acronym (or other listed form of a key term) is fine if any form is in the record.
        groups = [t for t in (terms or []) if t["re"].fullmatch(s.strip())]
        if any(in_record(f) for t in groups for f in t["forms"]):
            continue
        issues.append(f"skill_not_in_cv_history: '{s}'")
    return issues


def ats_coverage(cv_text, history, terms):
    """Which key terms the finished CV covers, and where missing ones could come from."""
    if not terms:
        return None
    marked = bool(history.get("current_markers"))
    cur_sk = history.get("skills_current") or []
    hist_parts = [("profile", history.get("profile", ""), True),
                  ("skills", ", ".join(cur_sk if marked else history.get("skills", [])), True),
                  ("qualifications", " ".join(history.get("qualifications_current" if marked else "qualifications") or []), True)]
    if marked:
        hist_parts += [("other skills", ", ".join(history.get("skills_other") or []), False),
                       ("older qualifications", " ".join(x for x in history.get("qualifications", [])
                                                         if x not in (history.get("qualifications_current") or [])), False)]
    for r in history["roles"]:
        for b in r["bullets"]:
            on = (b.get("on_cv") and r.get("on_cv")) if marked else True
            hist_parts.append((b["id"], " ".join([b["text"]] + [a["text"] for a in b.get("alts", [])]), on))
        hist_parts.append((r["id"] + " title or summary", r.get("title", "") + " " + r.get("summary", ""),
                           bool(r.get("on_cv")) or not marked))
    covered, missing_in, missing_out, worth = [], [], [], []
    for t in terms:
        m = t["re"].search(cv_text)
        if m:
            covered.append({"term": t["term"], "found_as": m.group(0)})
            continue
        where = [(label, on) for label, text, on in hist_parts if t["re"].search(text or "")]
        if any(on for _, on in where):
            missing_in.append({"term": t["term"], "in": [lb for lb, on in where if on][:5], "essential": t["essential"]})
        elif where:
            worth.append({"term": t["term"], "in": [lb for lb, _ in where][:5]})
        else:
            missing_out.append(t["term"])
    missing = [x["term"] for x in missing_in] + [x["term"] for x in worth] + missing_out
    return {"covered_count": len(covered), "total": len(terms), "covered": covered,
            "missing_in_record": missing_in, "missing_not_in_record": missing_out,
            "worth_considering": worth,
            "line": f"ATS: {len(covered)} of {len(terms)} key terms covered" +
                    (f". Missing: {', '.join(missing)}." if missing else ".")}


def letter_lint(let, history):
    issues = []
    paras, groups = [], []
    for item in let.get("body") or []:
        if isinstance(item, dict):
            groups.append(len(item.get("bullets") or []))
            paras += list(item.get("bullets") or [])
        else:
            paras.append(item)
    text = "\n".join(paras)
    low = text.lower()
    if "—" in text or "--" in text:
        issues.append("em_dash: remove every em-dash or '--'")
    hits = sorted({w for w in BANNED
                   if re.search(r"\b" + re.escape(w) + ("" if w == "leverag" else r"\b"), low)})
    if hits:
        issues.append(f"banned_words: {hits}")
    openers = [m.group(1) for m in ING_OPENER.finditer(text) if m.group(1).lower() not in ING_OK]
    if openers:
        issues.append(f"ing_opener: sentences open with {sorted(set(openers))}")
    if any(p.rstrip().endswith(":") for p in paras):
        issues.append("colon_setup: a sentence ends in a colon to set up a list")
    if len(re.findall(r"\b[\w'&-]+(?: [\w'&-]+){0,3}, [\w'&-]+(?: [\w'&-]+){0,3},? and \b", text)) > 2:
        issues.append("too_many_triplets: more than two 'X, Y and Z' lists")
    if len(groups) >= 2 and len(set(groups)) == 1:
        issues.append("symmetry: bullet groups are the same length; make them uneven (e.g. three then two)")
    if any(re.match(r"^\s*\*\*|^[A-Z][\w &]{2,30}:\s", b) for item in (let.get("body") or [])
           if isinstance(item, dict) for b in item.get("bullets") or []):
        issues.append("bold_label_bullet: bullets must start with the substance, not a label")
    asked = numbers(" ".join(str(x) for x in let.get("allowed_numbers") or []))
    allowed = numbers(current_cv_text(history), words=True) | asked
    anywhere = numbers(history_text(history), words=True) | asked
    extra = {x for x in numbers(text) if x and x not in allowed}
    older = {x for x in extra if x in anywhere}
    if older:
        issues.append(f"number_not_on_current_cv: {sorted(older)} only appear in content that isn't on the current CV")
    if extra - older:
        issues.append(f"number_not_in_cv_history: {sorted(extra - older)}")
    return issues


# ---------- PDF / pages ----------

def office():
    return shutil.which("soffice") or shutil.which("libreoffice")


def to_pdf(docx_path, outdir, tmpdir=None):
    exe = office()
    if not exe:
        return None
    # A private LibreOffice profile inside this run's own temporary folder (created once per run, then reused).
    profile = os.path.join(tmpdir or tempfile.mkdtemp(prefix="jsk_"), f"lo_profile_{os.getpid()}")
    try:
        subprocess.run([exe, f"-env:UserInstallation=file://{profile}", "--headless", "--convert-to", "pdf",
                        "--outdir", outdir, docx_path], check=True, capture_output=True, timeout=240)
    except Exception:
        return None
    pdf = os.path.join(outdir, os.path.splitext(os.path.basename(docx_path))[0] + ".pdf")
    return pdf if os.path.exists(pdf) else None


def page_count(pdf):
    if not pdf:
        return None
    try:
        from pypdf import PdfReader
        return len(PdfReader(pdf).pages)
    except Exception:
        try:
            with open(pdf, "rb") as fh:
                return len(re.findall(rb"/Type\s*/Page[^s]", fh.read())) or None
        except Exception:
            return None


def missing_fonts(path):
    import zipfile
    names = set()
    with zipfile.ZipFile(path) as z:
        for info in z.infolist():
            part = info.filename
            if part.startswith("word/") and part.endswith(".xml") and info.file_size <= engine.MAX_ZIP_PART:
                xml = z.read(part).decode("utf-8", errors="ignore")
                names.update(re.findall(r'w:(?:ascii|hAnsi)="([^"]+)"', xml))
    if not shutil.which("fc-list"):
        return []
    have = {n.strip().lower() for line in subprocess.run(["fc-list", ":", "family"], capture_output=True,
                                                          text=True).stdout.splitlines() for n in line.split(",")}
    return sorted(n for n in names if n and n.lower() not in have and n.lower() not in ("symbol", "courier", "wingdings"))


def preview(pdf, out_png_base):
    if not pdf or not shutil.which("pdftoppm"):
        return None
    try:
        subprocess.run(["pdftoppm", "-png", "-r", "50", "-f", "1", "-l", "1", "-singlefile", pdf, out_png_base],
                       check=True, capture_output=True, timeout=60)
        return out_png_base + ".png"
    except Exception:
        return None


def safe_name(name):
    name = re.sub(r'[/\\:*?"<>|]', "", name or "Document").strip()
    return re.sub(r"\s+", " ", name)[:120]


# ---------- main build ----------

LAYOUT_ISSUES = ("empty_bullet", "unfilled_placeholder", "leftover_theme_tag", "missing_heading", "over_page_limit",
                 "over_one_page", "pages_unknown", "no_roles", "build_failed", "The template map has no")


def needs_look(issues):
    """Only layout problems need a look at the page image; content issues are fixed from the report."""
    return any(i.startswith(LAYOUT_ISSUES) for i in issues)


def finish(path, pdf, args, result, tmpdir):
    before, after = engine.slim(path)
    result["bytes"] = after
    with open(path, "rb") as fh:           # for upload by file reference (no base64 in the conversation)
        result["sha256"] = hashlib.sha256(fh.read()).hexdigest()
    if args.pdf and pdf:
        keep = os.path.join(args.outdir, os.path.basename(pdf))
        shutil.copyfile(pdf, keep)
        result["pdf"] = keep
        with open(keep, "rb") as fh:
            result["pdf_sha256"] = hashlib.sha256(fh.read()).hexdigest()
    if args.b64:
        updir = os.path.join(args.outdir, "upload")
        os.makedirs(updir, exist_ok=True)
        b64 = os.path.join(updir, os.path.basename(path) + ".b64")
        with open(path, "rb") as src, open(b64, "w") as dst:
            dst.write(base64.b64encode(src.read()).decode())
        result["b64"] = b64
        result["b64_chars"] = os.path.getsize(b64)


def build_cv(job, history, mp, template, args, tmpdir):
    sel = job["cv"]
    mode = sel.get("mode") or ("select" if "roles" in sel else "full")
    res = {"job": job.get("id"), "kind": "cv", "mode": mode, "issues": [], "trimmed": []}
    if mode == "full":
        if not history.get("current_markers"):
            res["issues"].append("no_current_cv_markers: CV History doesn't mark the current CV yet; get the "
                                 "user's latest CV and mark it first")
            res["needs_visual_check"] = False
            return res, None
        n, problems = normalise_full(sel, history)
    else:
        n, problems = normalise_cv(sel, history)
    res["issues"] += problems
    if not n["roles"]:
        res["issues"].append("no_roles: the selection lists no valid roles")
        res["needs_visual_check"] = True
        return res, None
    if mode == "full":
        limit = current_pages(history, sel, args)
    else:
        limit = args.max_pages if sel.get("allow_max_pages") else args.target_pages
    out = os.path.join(args.outdir, safe_name(sel.get("filename") or f"CV - {job.get('id')}") + ".docx")
    terms = normalise_terms(job.get("ats_terms"))
    ops = [] if mode == "full" else drop_ops(n, terms)      # full mode never trims
    warnings = []

    def attempt(k):
        eff = apply_ops(n, ops[:k])
        spec, heads = assemble_cv(eff, history, mp, warnings)
        engine.build(template, spec, out)
        pdf = to_pdf(out, tmpdir, tmpdir)
        return eff, heads, pdf, page_count(pdf)

    eff, heads, pdf, pages = attempt(0)
    used = 0
    if pages is not None and pages > limit and ops:
        lo, hi = 1, len(ops)
        best = None
        last_built = None
        while lo <= hi:
            mid = (lo + hi) // 2
            built = attempt(mid)
            last_built = (mid, built)
            if built[3] is not None and built[3] <= limit:
                best = mid
                hi = mid - 1
            else:
                lo = mid + 1
        used = best if best is not None else len(ops)
        if last_built and last_built[0] == used:
            eff, heads, pdf, pages = last_built[1]      # the file on disk is already this version
        else:
            eff, heads, pdf, pages = attempt(used)
    res["file"], res["pages"], res["page_limit"] = out, pages, limit
    dropped = [x for kind, x in ops[:used] if kind == "bullet"]
    if dropped:
        res["trimmed"].append({"bullets_dropped": dropped})
    ks = [x for kind, x in ops[:used] if kind == "skill"]
    if ks:
        res["trimmed"].append({"skills_dropped": ks})
    if any(kind == "profile" for kind, _ in ops[:used]):
        res["trimmed"].append("profile_short_used")
    if any(kind == "other" for kind, _ in ops[:used]):
        res["trimmed"].append("other_section_dropped")
    if pages is None:
        res["issues"].append("pages_unknown: couldn't make a PDF to count pages (is LibreOffice installed?)")
    elif pages > limit and mode == "full":
        res["issues"].append(f"longer_than_current_cv: {pages} pages against {limit} for the current CV; "
                             f"shorten the rewordings (and the profile) back towards their original length")
    elif pages > limit:
        res["issues"].append(f"over_page_limit: still {pages} pages after trimming everything allowed; "
                             f"shorten the profile or choose fewer bullets")
    if mode == "full":
        long_ones = [b["id"] for r in eff["roles"] for b in r["bullets"]
                     if b["reworded"] and len(b["text"]) > 1.15 * len(b["original"]) + 5]
        if long_ones:
            res["notes"] = [f"rewordings more than 15% longer than the original: {', '.join(long_ones)}"]
    structural, paras = structural_issues(out)
    res["issues"] += structural
    body_text = "\n".join(t for t, _ in paras)
    for h in heads:
        if h not in body_text:
            res["issues"].append(f"missing_heading: '{h}'")
    if mode == "full":
        flat = re.sub(r"\s+", " ", body_text)
        for r in eff["roles"]:
            for b in r["bullets"]:
                if re.sub(r"\s+", " ", b["text"]) not in flat:
                    res["issues"].append(f"current_bullet_missing: {b['id']} isn't on the built CV")
        res["issues"] += full_mode_checks(eff, history)
    res["issues"] += cv_truth_issues(eff, history, terms)
    cov = ats_coverage(body_text, history, terms)
    if cov:
        res["ats"] = cov
        if cov["missing_in_record"]:
            res["issues"].append(("ats_term_dropped_by_rewording: " if mode == "full" else
                                  "ats_term_in_record_not_on_cv: ") + "; ".join(
                f"'{x['term']}' is in your record ({', '.join(x['in'])}) but not on this CV"
                for x in cov["missing_in_record"]))
    res["issues"] += warnings
    res["links"] = [{"text": t, "to": u} for t, u in getattr(engine.build, "last_links", [])]
    res["needs_visual_check"] = needs_look(res["issues"])
    res["bullets_per_role"] = {r["id"]: len(r["bullets"]) for r in eff["roles"]}
    finish(out, pdf, args, res, tmpdir)
    return res, pdf


def build_letter(job, history, mp, template, args, tmpdir):
    let = job["letter"]
    res = {"job": job.get("id"), "kind": "letter", "issues": []}
    out = os.path.join(args.outdir, safe_name(let.get("filename") or f"Cover Letter - {job.get('id')}") + ".docx")
    warnings = []
    spec = assemble_letter(let, history, mp, warnings)
    engine.build(template, spec, out)
    res["links"] = [{"text": t, "to": u} for t, u in getattr(engine.build, "last_links", [])]
    pdf = to_pdf(out, tmpdir, tmpdir)
    pages = page_count(pdf)
    res["file"], res["pages"] = out, pages
    if pages is not None and pages > 1:
        res["issues"].append(f"over_one_page: the letter runs to {pages} pages; tighten the wording")
    structural, _ = structural_issues(out)
    res["issues"] += structural + letter_lint(let, history) + warnings
    res["needs_visual_check"] = needs_look(structural + warnings)
    finish(out, pdf, args, res, tmpdir)
    return res, pdf


def sample_jobs(history):
    name = (history.get("contact") or {}).get("full_name") or "Sample"
    roles = [{"id": r["id"], "bullets": [b["id"] for b in r["bullets"][:4]]}
             for r in history["roles"] if not r.get("earlier")]
    first = history["roles"][0] if history["roles"] else {"bullets": [], "title": "", "company": ""}
    bullets = [b["text"] for b in first["bullets"][:3]] or ["Sample bullet."]
    cv = ({"mode": "full", "filename": f"{name} CV - Sample"} if history.get("current_markers")
          else {"filename": f"{name} CV - Sample", "roles": roles})
    return {"jobs": [{"id": "sample",
                      "cv": cv,
                      "letter": {"filename": f"{name} Cover Letter - Sample", "date": "1 January 2026",
                                 "recipient": ["Hiring Manager", "Sample Company Ltd", "Sample Town"],
                                 "greeting": "Dear Hiring Manager,",
                                 "body": [history.get("profile") or "Sample opening paragraph.",
                                          "This is a sample paragraph to show the layout of your cover letters.",
                                          {"bullets": bullets},
                                          "This is a sample closing paragraph."],
                                 "closing": "Yours sincerely,"}}]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--jobs")
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--outdir")
    ap.add_argument("--target-pages", type=int, default=2)
    ap.add_argument("--max-pages", type=int, default=3)
    ap.add_argument("--pdf", action="store_true")
    ap.add_argument("--b64", action="store_true")
    ap.add_argument("--preview", default="first", choices=["first", "flagged", "all", "none"])
    args = ap.parse_args()
    args.max_pages = max(args.max_pages, args.target_pages)
    W = args.workdir
    args.outdir = args.outdir or os.path.join(W, "out")
    os.makedirs(args.outdir, exist_ok=True)

    def load(name, required=True):
        path = os.path.join(W, name)
        if not os.path.exists(path):
            if required:
                sys.exit(f"Missing {name} in {W}.")
            return None
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)

    history = load("cv_history.json")
    cv_map = load("cv_map.json", required=False)
    letter_map = load("letter_map.json", required=False)
    cv_tpl = os.path.join(W, "cv_template.docx")
    let_tpl = os.path.join(W, "letter_template.docx")
    if args.sample:
        jobs = sample_jobs(history)
        if args.preview == "first":
            args.preview = "all"
    elif args.jobs:
        with open(args.jobs, encoding="utf-8") as fh:
            jobs = json.load(fh)
    else:
        sys.exit("Give --jobs FILE or --sample.")

    results, fonts = [], set()
    first_cv_done = False
    with tempfile.TemporaryDirectory() as tmpdir:
        for job in jobs.get("jobs", []):
            for kind in ("cv", "letter"):
                if not job.get(kind):
                    continue
                tpl, mp = (cv_tpl, cv_map) if kind == "cv" else (let_tpl, letter_map)
                if mp is None or not os.path.exists(tpl):
                    results.append({"job": job.get("id"), "kind": kind, "needs_visual_check": False,
                                    "issues": [f"missing_template: no {kind} template or map in the work folder; "
                                               f"run job-search-setup (CV layout)"]})
                    continue
                try:
                    res, pdf = (build_cv if kind == "cv" else build_letter)(job, history, mp, tpl, args, tmpdir)
                except Exception as e:  # keep going with the other documents
                    results.append({"job": job.get("id"), "kind": kind, "needs_visual_check": True,
                                    "issues": [f"build_failed: {e}"]})
                    continue
                if res.get("file"):
                    fonts.update(missing_fonts(res["file"]))
                    want = (args.preview == "all" or res.get("needs_visual_check") and args.preview != "none"
                            or (args.preview == "first" and kind == "cv" and not first_cv_done))
                    if want and pdf:
                        base = os.path.join(args.outdir, f"preview_{safe_name(str(job.get('id')))}_{kind}")
                        res["preview"] = preview(pdf, base)
                    if kind == "cv":
                        first_cv_done = True
                results.append(res)
    summary = {"documents": results,
               "all_clear": all(not r.get("issues") for r in results),
               "fonts_missing_for_pdf": sorted(fonts)}
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
