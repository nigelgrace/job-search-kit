#!/usr/bin/env python3
"""Filter job listings against the user's Preferences, and turn graded evidence into scores.

Claude makes the judgements (what fits, how far away, which level). This script applies the
fixed rules and the arithmetic, so they come out the same every time.

Usage:
    python3 score_jobs.py filter --prefs preferences.txt --listings listings.txt
                                  [--log job-log.xlsx] [--today YYYY-MM-DD]
    python3 score_jobs.py score  --prefs preferences.txt --jobs grades.json [--size N] [--test]

filter
    listings.txt has one listing per line, ten fields separated by "|":
        number|title|company|town|pattern|office days|pay|posted|contract|flags
    Leave a field empty when the listing doesn't say. "posted" is YYYY-MM-DD or an age in days ("3d").
    Several possible towns are separated by "/". Flags, separated by commas:
        agency   a recruiter's listing with no employer named
        far      clearly beyond the user's maximum commute
    --log is the Job Search Log downloaded as .xlsx, or a text file with one job key per line. Listings
    already in it and still hidden are printed as SEEN.
    Prints KEEP, OUT, SEEN and SAME lines, then a count of each reason. A missing detail never rules a job out.

score
    grades.json: {"jobs": [{"n": 3, "essential": ["direct", "adjacent"], "desirable": ["dated"],
                            "dealbreaker": "", "title": "same", "place": "near", "pattern": "stated",
                            "level": "match", "posted": "2026-12-18"}]}
    essential, desirable: direct | dated | adjacent | none, one per requirement
    dealbreaker:          a few words naming it, or "" for none
    title:                same | one level | related | other
    place:                remote | near | within | extra | region
    pattern:              stated | not stated          (not needed for remote)
    level:                match | match, no pay | off
    Prints one line per job, best first: number | score | breakdown | result.

Standard library only.
"""
import argparse
import datetime
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from fractions import Fraction as F

PARTS = ("experience", "title", "location", "level")
PART_NAMES = {"experience": "Experience", "title": "Title", "location": "Location", "level": "Level and pay"}
WEIGHT_LABELS = {"experience": "weight - experience fit", "title": "weight - job title match",
                 "location": "weight - location and work pattern", "level": "weight - seniority and salary"}
DEFAULT_WEIGHTS = {"experience": 40, "title": 25, "location": 20, "level": 15}
EVIDENCE = {"direct": F(1), "dated": F(6, 10), "adjacent": F(4, 10), "none": F(0)}
TITLE = {"same": F(1), "one level": F(7, 10), "related": F(4, 10), "other": F(0)}
LEVEL = {"match": F(1), "match, no pay": F(7, 10), "off": F(3, 10)}
PLACE = {"stated": {"near": F(1), "within": F(7, 10), "extra": F(3, 10), "region": F(5, 10)},
         "not stated": {"near": F(6, 10), "within": F(4, 10), "extra": F(3, 10), "region": F(5, 10)}}
DEALBREAKER_CAP = 60         # most a job with a deal-breaker can score
MIN_EXPERIENCE_GAP = 10      # experience needed, as a % of its points, is the threshold minus this
TEST_THRESHOLD = 55          # a test run may show its best job from here

FIELDS = ("n", "title", "company", "town", "pattern", "days", "pay", "posted", "contract", "flags")
DETAIL_FIELDS = ("pattern", "days", "pay", "posted", "contract")
COMPANY_SUFFIX = re.compile(r"\b(ltd|limited|plc|llp|group)\b\.?", re.I)
KEY_SUFFIX = re.compile(r"\b(ltd|limited|plc|llp)\b\.?", re.I)       # left out of job keys ("Group" stays)
REGION = re.compile(r"shire$|midlands|england|kingdom|scotland|wales|^(uk|remote|nationwide|city|central|greater"
                    r"|north|south|east|west)\b|^(home based|united)$")
FILLER = re.compile(r"\b(senior|uk)\b|\b(?:ref(?:erence)?\b\W*)?[a-z]{0,4}\d{3,}\b", re.I)
AGENCIES = {"michael page", "michael page finance", "page personnel", "page executive", "hays", "robert half",
            "reed", "robert walters", "morgan mckinley", "adecco", "randstad", "manpower", "pertemps",
            "gleeson recruitment", "sf partners", "marc daniels", "marc daniels specialist recruitment"}
MD_ESCAPE = re.compile(r"\\([\\`*_{}\[\]()#+\-.!|=&<>~])")
CURRENCY = {"united kingdom": "£", "uk": "£", "ireland": "€", "united states": "$", "usa": "$", "us": "$"}


class InputError(Exception):
    pass


# ---------------------------------------------------------------- Preferences

def number(text):
    """'£60k' -> 60000, '500/day' -> 500, '' -> None."""
    m = re.search(r"(\d+(?:\.\d+)?)\s*(k\b)?", re.sub(r"[£$€,]", "", text or ""), re.I)
    return float(m.group(1)) * (1000 if m.group(2) else 1) if m else None


def yes(text):
    return (text or "").strip().lower() in ("yes", "y", "true", "on")


def items(text):
    return [x.strip() for x in (text or "").split(",") if x.strip()]


def read_prefs(path):
    """Settings used here, plus notes about anything corrected. Other settings are left to Claude."""
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        text = MD_ESCAPE.sub(r"\1", fh.read())
    raw = {}
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("==") and "JOB SOURCES" in line.upper():
            break                                   # source blocks have their own labels
        if not line or line.startswith("==") or line.lower().startswith("help:") or ":" not in line:
            continue
        label, value = line.split(":", 1)
        raw[re.sub(r"\s+", " ", label).strip().lower()] = value.strip()
    if "target job titles" not in raw and "score threshold" not in raw:
        raise InputError(f"{path} doesn't look like the Preferences document")
    notes = []

    def whole(label, default, low, high):
        value = number(raw.get(label.lower(), ""))
        if value is None:
            if raw.get(label.lower()):
                notes.append(f"{label}: '{raw[label.lower()]}' isn't a number, so {default} was used")
            return default
        fixed = int(min(max(value, low), high))
        if fixed != value:
            notes.append(f"{label}: {value:g} changed to {fixed} (allowed: {low} to {high})")
        return fixed

    salary = number(raw.get("minimum salary", ""))
    if salary and salary < 1000:
        notes.append(f"Minimum salary: {salary:g} read as {salary * 1000:g}")
        salary *= 1000
    weights = {}
    for part in PARTS:
        value = number(raw.get(WEIGHT_LABELS[part], ""))
        weights[part] = DEFAULT_WEIGHTS[part] if value is None else value
    total = sum(weights.values())
    if total == 0:
        notes.append("All four scoring weights are 0, so the defaults were used")
        weights = dict(DEFAULT_WEIGHTS)
    elif total != 100:
        scaled = share_out({p: F(weights[p]) * 100 / F(total) for p in PARTS}, 100)
        notes.append("Scoring weights add up to %g, so they were scaled to %s"
                     % (total, "/".join(str(scaled[p]) for p in PARTS)))
        weights = scaled
    else:
        weights = share_out({p: F(weights[p]) for p in PARTS}, 100)

    contract = raw.get("contract type", "").strip().lower() or "permanent"
    return {
        "threshold": whole("Score threshold", 70, 0, 100),
        "size": whole("Shortlist size", 5, 1, 10),
        "hide_days": whole("Hide previously seen jobs for (days)", 30, 0, 365),
        "max_age": whole("Maximum posting age (days)", 14, 1, 60),
        "max_days": whole("Maximum office days per week", 3, 0, 5),
        "min_salary": salary, "min_day_rate": number(raw.get("minimum day rate", "")),
        "patterns": patterns_in(raw.get("work patterns", "")) or {"hybrid", "remote"},
        "contract": contract if contract in ("permanent", "contract", "both") else "both",
        "companies": items(raw.get("excluded companies")), "locations": items(raw.get("excluded locations")),
        "title_words": items(raw.get("excluded title words")), "extra_towns": items(raw.get("extra towns")),
        "no_agencies": yes(raw.get("exclude agency listings")),
        "currency": CURRENCY.get(raw.get("country", "").strip().lower() or "united kingdom"),
        "weights": weights, "notes": notes}


# ---------------------------------------------------------------- Listings

def plain(text):
    """Lower case, punctuation removed, spaces collapsed: 'Head of FP&A' -> 'head of fpa'."""
    return " ".join("".join(c for c in (text or "").lower() if c.isalnum() or c.isspace()).split())


def agency_name(company):
    m = re.match(r"\s*agency\s*:\s*(.*?)\s*(?:\(.*\))?\s*$", company or "", re.I)
    return m.group(1) if m else None


def company_core(company):
    """Company name for comparing: no 'Ltd', 'plc', 'Limited', 'LLP' or 'Group', and no 'Agency:' wrapper."""
    name = agency_name(company) or company or ""
    return plain(COMPANY_SUFFIX.sub(" ", name)) or plain(name)


def is_agency(job):
    return "agency" in job["flags"] or agency_name(job["company"]) is not None or company_core(job["company"]) in {
        company_core(a) for a in AGENCIES}


def town_words(town):
    """'Burton-on-Trent' -> ['burton', 'on', 'trent'], so the key's first word is 'burton'."""
    return plain(re.sub(r"[-/]", " ", town or "")).split()


def job_key(job):
    name = agency_name(job["company"]) or job["company"]
    company = plain(KEY_SUFFIX.sub(" ", name)) or plain(name)
    if is_agency(job):
        company = "agency:" + company
    town = town_words(job["town"])
    return f"{company} | {plain(job['title'])} | {town[0] if town else ''}".strip()


def same_job_key(job):
    """As job_key, but ignoring the differences that don't make it a different job."""
    town = town_words(job["town"].split(",")[0])
    return company_core(job["company"]), title_core(job["title"]), town


def title_core(title):
    return plain(FILLER.sub(" ", title)) or plain(title)


def same_place(a, b):
    """True when two places are clearly the same: 'Harrogate' and 'Starbeck, Harrogate'."""
    def parts(text):
        text = re.sub(r"\(.*?\)", " ", text or "")
        return [p for p in (" ".join(town_words(x)) for x in text.split(",")) if p]
    a, b = parts(a), parts(b)
    if not a or not b:
        return False
    return a[0] == b[0] or (a[0] in b and not REGION.search(a[0])) or (b[0] in a and not REGION.search(b[0]))


# ---------------------------------------------------------------- The job log

def read_xlsx(path):
    """{tab name: [{header: text}]} from a Google Sheets .xlsx download."""
    m = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    rel = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    text = lambda node: "".join(t.text or "" for t in node.iter(m + "t"))
    tabs = {}
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        shared = [text(si) for si in ET.fromstring(z.read("xl/sharedStrings.xml"))] \
            if "xl/sharedStrings.xml" in names else []
        targets = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
        for sheet in ET.fromstring(z.read("xl/workbook.xml")).iter(m + "sheet"):
            target = targets[sheet.get(rel)]
            root = ET.fromstring(z.read(target.lstrip("/") if target.startswith("/") else "xl/" + target))
            header, rows = None, []
            for row in root.iter(m + "row"):
                cells = {}
                for c in row.iter(m + "c"):
                    value = c.find(m + "v")
                    got = text(c) if c.get("t") == "inlineStr" else "" if value is None else value.text or ""
                    if c.get("t") == "s" and got:
                        got = shared[int(got)]
                    cells[re.sub(r"\d", "", c.get("r", ""))] = got.strip()
                if header is None:
                    header = cells
                elif any(cells.values()):
                    rows.append({header[k]: v for k, v in cells.items() if header.get(k)})
            tabs[sheet.get("name")] = rows
    return tabs


def log_date(text):
    """A log date as typed (2026-12-18) or as a spreadsheet day number."""
    try:
        if re.fullmatch(r"\d{5}(\.\d+)?", text or ""):
            return datetime.date(1899, 12, 30) + datetime.timedelta(days=int(float(text)))
        return datetime.date.fromisoformat((text or "")[:10])
    except ValueError:
        return None


def read_log(path, hide_days, today):
    """Jobs in the log that are still hidden."""
    entries = []

    def add(company, title, town, when, note):
        company = re.sub(r"\((agency|employer not named)[^)]*\)", " ", company or "", flags=re.I)
        entries.append({"core": company_core(company), "title": title_core(title or ""), "town": town or "",
                        "note": f"{when or 'undated'} {note}"})

    if not zipfile.is_zipfile(path):
        with open(path, encoding="utf-8-sig") as fh:
            for line in fh:
                cells = [c.strip() for c in line.split("|")]
                if len(cells) == 3:
                    add(*cells, "", "log")
        return entries
    tabs = read_xlsx(path)
    if "Shortlisted" not in tabs or "Reviewed" not in tabs:
        raise InputError(f"{path} isn't the Job Search Log: no Shortlisted or Reviewed tab")
    for tab in ("Shortlisted", "Reviewed"):
        for row in tabs[tab]:
            if tab == "Reviewed" and not row.get("Job key"):
                continue                            # passed or not read: free to come back
            when, status = log_date(row.get("Date found")), row.get("Status", "")
            if not status and when and (today - when).days > hide_days:
                continue
            add(row.get("Company"), row.get("Job title"), row.get("Location"), when, status or tab)
    return entries


def alike(a, b):
    """Same company name, or one is a shorter form of the other: 'acme' and 'acme fresh foods'."""
    return bool(a and b) and ((a + " ").startswith(b + " ") or (b + " ").startswith(a + " "))


def find_seen(job, entries):
    """(certain match, possible match). Possible: same title, but the place or company name isn't quite the same."""
    core, title = company_core(job["company"]), title_core(job["title"])
    found = [e for e in entries if alike(core, e["core"]) and e["title"] == title]
    certain = [e for e in found if e["core"] == core and same_place(job["town"], e["town"])]
    return (certain or [None])[-1], (found or [None])[-1]


def patterns_in(text):
    t = (text or "").lower()
    found = set()
    if re.search(r"\bremote\b|home[- ]based|work(ing)? from home", t):
        found.add("remote")
    if "hybrid" in t:
        found.add("hybrid")
    if re.search(r"on[- ]?site|office[- ]based", t):
        found.add("on-site")
    return found


def age_in_days(text, today):
    """Days since posting, or None if it isn't clear."""
    t = (text or "").strip().lower()
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", t)
    if m:
        try:
            return max(0, (today - datetime.date(*map(int, m.groups()))).days)
        except ValueError:
            return None
    m = re.fullmatch(r"(\d+)\s*\+?\s*d(ays?)?( ago)?", t)
    if m:
        return int(m.group(1))
    return {"today": 0, "just posted": 0, "yesterday": 1}.get(t)


def top_pay(text, currency):
    """('year' or 'day', highest figure), or None when it can't be read safely."""
    t = (text or "").lower().replace(",", "")
    symbols = set(re.findall(r"[£$€]", t))
    if not t or (currency and symbols and symbols != {currency}):
        return None
    if re.search(r"hour|\bph\b|/\s*hr|month|\bpcm\b|week|\bpw\b", t):
        return None
    amounts = [float(n) * (1000 if k else 1)
               for n, k in re.findall(r"(\d+(?:\.\d+)?)\s*(k\b)?(?!\s*%|\d|\.\d)", t)]
    if not amounts:
        return None
    top = max(amounts)
    if re.search(r"\bday\b|\bdaily\b|\bpd\b|\bp/d\b", t):
        return "day", top
    if top >= 10000:
        return "year", top
    return None                                     # too small for a salary, and not called a day rate


def contract_kind(text):
    t = (text or "").lower()
    permanent = bool(re.search(r"\bperm(anent)?\b", t))
    fixed = bool(re.search(r"fixed[- ]term|\bftc\b|maternity", t))
    contract = bool(re.search(r"\bcontract(or)?\b|\binterim\b|\btemp(orary)?\b", t)) and not fixed
    if permanent and (contract or fixed):
        return None
    return "permanent" if permanent else "fixed" if fixed else "contract" if contract else None


def has_phrase(phrase, text):
    phrase = plain(phrase)
    return bool(phrase) and re.search(r"\b" + re.escape(phrase) + r"s?\b", plain(text)) is not None


def read_listings(path):
    jobs, seen = [], set()
    with open(path, encoding="utf-8-sig") as fh:
        for line_no, line in enumerate(fh, 1):
            if not line.strip():
                continue
            cells = [c.strip() for c in line.rstrip("\r\n").split("|")]
            if len(cells) != len(FIELDS):
                raise InputError(f"line {line_no} has {len(cells)} fields, not {len(FIELDS)}: {line.strip()[:80]}")
            job = dict(zip(FIELDS, cells))
            if not job["n"].isdigit() or job["n"] in seen:
                raise InputError(f"line {line_no}: '{job['n']}' isn't a new listing number")
            if not job["title"]:
                raise InputError(f"line {line_no}: listing {job['n']} has no title")
            job["flags"] = {f.strip().lower() for f in job["flags"].split(",") if f.strip()}
            unknown = job["flags"] - {"agency", "far"}
            if unknown:
                raise InputError(f"line {line_no}: listing {job['n']} has an unknown flag: {', '.join(sorted(unknown))}")
            seen.add(job["n"])
            jobs.append(job)
    return jobs


def merge_duplicates(jobs, today):
    """Keep the most detailed copy of each job, filling its gaps from the others."""
    groups = {}
    for job in jobs:
        key = same_job_key(job)
        if not key[0]:                              # no company given: can't tell, so never merge
            key = ("", job["n"], [])
        groups.setdefault(str(key), []).append(job)
    kept, same = [], []
    for group in groups.values():
        best = max(group, key=lambda j: sum(bool(j[f]) for f in DETAIL_FIELDS))
        for other in group:
            if other is best:
                continue
            same.append((other["n"], best["n"]))
            for field in DETAIL_FIELDS:
                best[field] = best[field] or other[field]
        dated = [(age_in_days(j["posted"], today), j["posted"]) for j in group]
        dated = [d for d in dated if d[0] is not None]
        if dated:
            best["posted"] = min(dated)[1]          # the newest posting counts
        kept.append(best)
    return kept, same


def rule_out(job, p, today):
    """(reason or None, flags for a job that stays). Rules run in the documented order."""
    flags = []
    core = company_core(job["company"])
    for name in p["companies"]:
        if core and core == company_core(name):
            return "Excluded company", flags
        if core and has_phrase(company_core(name), core):
            flags.append(f"similar to excluded company {name}")
    towns = [t for t in re.split(r"/|;|\bor\b", job["town"]) if t.strip()]
    if towns and all(any(has_phrase(x, t) for x in p["locations"]) for t in towns):
        return "Excluded location", flags
    for word in p["title_words"]:
        if has_phrase(word, job["title"]):
            return f"Excluded title word ({word})", flags
    if p["no_agencies"] and is_agency(job):
        return "Agency listing", flags
    age = age_in_days(job["posted"], today)
    if age is None:
        flags.append("date not stated")
    elif age > p["max_age"]:
        return f"Posted {age} days ago", flags
    patterns = patterns_in(job["pattern"])
    if patterns and not patterns & p["patterns"]:
        return f"Work pattern ({' or '.join(sorted(patterns))})", flags
    remote_ok = "remote" in patterns and "remote" in p["patterns"]
    days = [float(d) for d in re.findall(r"\d+(?:\.\d+)?", job["days"])]
    if patterns & {"hybrid"} and not remote_ok:
        if not days:
            flags.append("days on site not stated")
        elif min(days) > p["max_days"] and not ("on-site" in patterns and "on-site" in p["patterns"]):
            return f"Too many office days ({min(days):g})", flags
    elif not patterns:
        flags.append("work pattern not stated")
    pay = top_pay(job["pay"], p["currency"])
    if pay is None:
        flags.append("salary unclear" if re.search(r"\d", job["pay"]) else "salary not stated")
    elif pay[0] == "year" and p["min_salary"] and pay[1] < p["min_salary"]:
        return "Salary below minimum", flags
    elif pay[0] == "day" and p["min_day_rate"] and pay[1] < p["min_day_rate"]:
        return "Day rate below minimum", flags
    kind = contract_kind(job["contract"])
    if kind == "fixed" and p["contract"] == "permanent":
        flags.append("fixed-term")                  # neither clearly permanent nor a day-rate contract
    elif kind in ("permanent", "contract") and p["contract"] not in ("both", kind):
        return f"Contract type ({job['contract']})", flags
    if "far" in job["flags"] and not remote_ok and not any(
            has_phrase(x, job["town"]) for x in p["extra_towns"]):
        return "Too far to commute", flags
    return None, flags


def run_filter(args):
    p = read_prefs(args.prefs)
    today = datetime.date.fromisoformat(args.today) if args.today else datetime.date.today()
    jobs = read_listings(args.listings)
    kept, same = merge_duplicates(jobs, today)
    log = read_log(args.log, p["hide_days"], today) if args.log else []
    reasons, keep_lines, out_lines, seen_lines = {}, [], [], []
    for job in sorted(kept, key=lambda j: int(j["n"])):
        certain, possible = find_seen(job, log)
        if certain:
            seen_lines.append(f"SEEN {job['n']} | {certain['note']}")
            continue
        reason, flags = rule_out(job, p, today)
        if possible:
            flags.append(f"maybe in the log: {possible['note']}, {possible['town']}")
        others = [o["n"] for o in kept if o is not job and title_core(o["title"]) == title_core(job["title"])
                  and alike(company_core(o["company"]), company_core(job["company"]))]
        if others:
            flags.append("maybe the same job as " + ", ".join(others))
        if reason:
            out_lines.append(f"OUT {job['n']} | {job_key(job)} | {reason}")
            group = re.sub(r"\s*\(.*\)$", "", reason)
            group = "Too old" if group.startswith("Posted") else group
            reasons[group] = reasons.get(group, 0) + 1
        else:
            keep_lines.append(f"KEEP {job['n']} | {job_key(job)} | {', '.join(flags)}")
    for note in p["notes"]:
        print("FIXED " + note)
    for line in keep_lines + out_lines + seen_lines:
        print(line)
    if same:
        print("SAME " + ", ".join(f"{a}={b}" for a, b in same))
    print(f"TOTAL {len(jobs)} read, {len(same)} duplicates, {len(seen_lines)} already seen, {len(out_lines)} ruled out, {len(keep_lines)} kept")
    if reasons:
        print("REASONS " + "; ".join(f"{k} {v}" for k, v in sorted(reasons.items(), key=lambda kv: -kv[1])))


# ---------------------------------------------------------------- Scores

def share_out(exact, total):
    """Whole numbers adding up to total: round down, then give 1 each to the largest fractions."""
    whole = {p: int(exact[p]) for p in PARTS}
    order = sorted(PARTS, key=lambda p: (-(exact[p] - whole[p]), PARTS.index(p)))
    for p in order[:total - sum(whole.values())]:
        whole[p] += 1
    return whole


def pick(job, field, table):
    value = str(job.get(field, "")).strip().lower()
    if value not in table:
        raise InputError(f"job {job.get('n', '?')}: {field} is '{job.get(field, '')}'. Use one of: "
                         + " | ".join(table))
    return table[value]


def score_job(job, p):
    if not isinstance(job, dict) or "n" not in job:
        raise InputError("every job needs a number, \"n\"")
    earned, possible = F(0), F(0)
    for field, worth in (("essential", 2), ("desirable", 1)):
        grades = job.get(field) or []
        if not isinstance(grades, list):
            raise InputError(f"job {job['n']}: {field} must be a list of grades")
        for grade in grades:
            earned += worth * pick({"n": job["n"], field: grade}, field, EVIDENCE)
            possible += worth
    if not possible:
        raise InputError(f"job {job['n']}: no requirements were graded")
    dealbreaker = job.get("dealbreaker") or ""
    if not isinstance(dealbreaker, str):
        raise InputError(f"job {job['n']}: dealbreaker must be a few words, or \"\"")
    share = earned / possible
    if dealbreaker:
        share = min(share, F(1, 2))
    if str(job.get("place", "")).strip().lower() == "remote":
        location = F(1)
    else:
        location = pick(job, "place", pick({"n": job["n"], "pattern": job.get("pattern", "")}, "pattern", PLACE))
    w = p["weights"]
    exact = {"experience": share * w["experience"], "title": pick(job, "title", TITLE) * w["title"],
             "location": location * w["location"], "level": pick(job, "level", LEVEL) * w["level"]}
    total = int(sum(exact.values()))                # always rounded down
    points = share_out(exact, total)
    line = " · ".join(f"{PART_NAMES[x]} {points[x]}/{w[x]}" for x in PARTS if w[x])
    if dealbreaker and total > DEALBREAKER_CAP:
        total = DEALBREAKER_CAP
        line += f" (capped at {DEALBREAKER_CAP}: {dealbreaker.strip()})"
    try:
        posted = datetime.date.fromisoformat(str(job.get("posted") or "")).toordinal()
    except ValueError:
        posted = 0
    return {"n": job["n"], "score": total, "line": line, "share": share, "points": points["experience"],
            "posted": posted}


def passes(result, threshold, weights):
    enough = not weights["experience"] or result["share"] * 100 >= threshold - MIN_EXPERIENCE_GAP
    return result["score"] >= threshold, enough


def run_score(args):
    p = read_prefs(args.prefs)
    with open(args.jobs, encoding="utf-8-sig") as fh:
        try:
            jobs = json.load(fh)["jobs"]
        except (ValueError, KeyError, TypeError) as err:
            raise InputError(f"{args.jobs} isn't valid: {err}")
    size = min(max(args.size, 1), 10) if args.size else (1 if args.test else p["size"])
    threshold, w = p["threshold"], p["weights"]
    results = sorted((score_job(j, p) for j in jobs), key=lambda r: (-r["score"], -r["posted"]))
    place = 0
    for r in results:
        score_ok, experience_ok = passes(r, threshold, w)
        if score_ok and experience_ok:
            place += 1
            r["result"] = f"SHORTLIST {place}" if place <= size else f"Passed, but over your shortlist size ({r['score']})"
        elif score_ok:
            r["result"] = f"Not enough matching experience ({r['points']}/{w['experience']})"
        else:
            r["result"] = f"Below threshold ({r['score']})"
    if args.test and not place and threshold > TEST_THRESHOLD:
        for r in results:
            if all(passes(r, TEST_THRESHOLD, w)):
                r["result"] = "SHORTLIST 1 (below threshold, test run)"
                break
    for note in p["notes"]:
        print("FIXED " + note)
    print(f"THRESHOLD {threshold}, shortlist size {size}")
    for r in results:
        print(f"{r['n']} | {r['score']} | {r['line']} | {r['result']}")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")    # "£" and "·" on Windows
    ap = argparse.ArgumentParser(description="Filter and score job listings.")
    sub = ap.add_subparsers(dest="command", required=True)
    f = sub.add_parser("filter")
    f.add_argument("--prefs", required=True)
    f.add_argument("--listings", required=True)
    f.add_argument("--log")
    f.add_argument("--today")
    s = sub.add_parser("score")
    s.add_argument("--prefs", required=True)
    s.add_argument("--jobs", required=True)
    s.add_argument("--size", type=int)
    s.add_argument("--test", action="store_true")
    args = ap.parse_args()
    try:
        run_filter(args) if args.command == "filter" else run_score(args)
    except (InputError, OSError, UnicodeDecodeError, zipfile.BadZipFile, KeyError, ET.ParseError) as err:
        sys.exit(f"ERROR {err}")


if __name__ == "__main__":
    main()
