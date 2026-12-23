import json
import os
import subprocess
import sys
import zipfile
from xml.sax.saxutils import escape

import pytest

from conftest import SCRIPTS

TODAY = "2026-12-22"
PREFS = {
    "Country": "United Kingdom", "Target job titles": "Head of Finance", "Contract type": "Permanent",
    "Minimum salary": "60000", "Minimum day rate": "450", "Work patterns": "Hybrid, Remote",
    "Maximum office days per week": "3", "Maximum posting age (days)": "14", "Extra towns": "Leeds",
    "Excluded companies": "Badco Ltd", "Excluded locations": "Slough", "Excluded title words": "Trainee",
    "Exclude agency listings": "No", "Shortlist size": "5", "Score threshold": "70",
}
FIELDS = ("title", "company", "town", "pattern", "days", "pay", "posted", "contract", "flags")
GOOD = {"title": "Head of Finance", "company": "Acme Group", "town": "Birmingham", "pattern": "Hybrid", "days": "2",
        "pay": "£70,000", "posted": "2026-12-20", "contract": "Permanent", "flags": ""}


def run(tmp_path, *args):
    return subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "score_jobs.py"), *map(str, args)],
                          capture_output=True, encoding="utf-8", timeout=60)


def write_prefs(tmp_path, **changes):
    path = tmp_path / "preferences.txt"
    lines = [f"{k}: {v}" for k, v in {**PREFS, **changes}.items()]
    path.write_text("== SETTINGS ==\nHelp: Score threshold: 5\n" + "\n".join(lines) +
                    "\n\n== JOB SOURCES ==\nSource: Indeed\nCountry: France\n", encoding="utf-8")
    return path


def filtered(tmp_path, *listings, log=None, **prefs):
    """Run the filter. Returns {number: (KEEP or OUT, key, reason or flags)} and the whole output."""
    path = tmp_path / "listings.txt"
    rows = ["|".join([str(i), *({**GOOD, **job}[f] for f in FIELDS)]) for i, job in enumerate(listings, 1)]
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    proc = run(tmp_path, "filter", "--prefs", write_prefs(tmp_path, **prefs), "--listings", path, "--today", TODAY,
               *(("--log", log) if log else ()))
    assert proc.returncode == 0, proc.stderr
    out = {}
    for line in proc.stdout.splitlines():
        if line.startswith(("KEEP ", "OUT ")):
            head, *middle, last = [x.strip() for x in line.split(" | ")]
            verdict, n = head.split()
            out[int(n)] = (verdict, " | ".join(middle), last)
    return out, proc.stdout


@pytest.mark.parametrize("change, reason", [
    ({"company": "BADCO"}, "Excluded company"),
    ({"company": "Agency: Badco (employer not named)"}, "Excluded company"),
    ({"town": "Slough, Berkshire"}, "Excluded location"),
    ({"title": "Trainee Accountant"}, "Excluded title word (Trainee)"),
    ({"posted": "2026-12-01"}, "Posted 21 days ago"),
    ({"posted": "15d"}, "Posted 15 days ago"),
    ({"pattern": "On-site", "days": ""}, "Work pattern (on-site)"),
    ({"days": "4"}, "Too many office days (4)"),
    ({"pay": "£45,000 - £55,000"}, "Salary below minimum"),
    ({"pay": "£400 per day"}, "Day rate below minimum"),
    ({"contract": "Contract"}, "Contract type (Contract)"),
    ({"flags": "far"}, "Too far to commute"),
])
def test_rules_exclude(tmp_path, change, reason):
    out, _ = filtered(tmp_path, change)
    assert out[1][0] == "OUT" and out[1][2] == reason


@pytest.mark.parametrize("change", [
    {},
    {"posted": "2026-12-08"},                                   # exactly 14 days old
    {"posted": ""}, {"posted": "recently"}, {"pattern": "", "days": ""}, {"days": ""}, {"pay": ""},
    {"pay": "Competitive"}, {"contract": ""}, {"contract": "Full-time"}, {"town": ""},
    {"pay": "£55,000 - £65,000"}, {"pay": "£60k"}, {"pay": "£55-65k"},
    {"pay": "£35 per hour"}, {"pay": "$50,000"},                # can't be compared safely
    {"pay": "£70,000 + 10% bonus"},
    {"contract": "12 month fixed term"}, {"contract": "Permanent or contract"},
    {"days": "2-4"}, {"days": "3"}, {"pattern": "On-site or hybrid"},
    {"pattern": "Remote", "days": "", "flags": "far"},          # distance doesn't matter
    {"town": "Leeds", "flags": "far"},                          # an extra town
    {"town": "Slough / Birmingham"},                            # one of its towns is fine
    {"title": "Finance Lead, Retraineeships"},
    {"company": "Badcoms"},
])
def test_unclear_or_acceptable_details_never_exclude(tmp_path, change):
    out, text = filtered(tmp_path, change)
    assert out[1][0] == "KEEP", text


def test_agency_rule(tmp_path):
    jobs = [{"company": "Hays"}, {"company": "Someone", "flags": "agency"}, {"company": "Acme"}]
    out, _ = filtered(tmp_path, *jobs, **{"Exclude agency listings": "Yes"})
    assert [out[n][0] for n in (1, 2, 3)] == ["OUT", "OUT", "KEEP"]
    assert out[1][2] == "Agency listing"


def test_job_keys(tmp_path):
    out, _ = filtered(tmp_path, {"title": "Head of FP&A"},
                      {"title": "Finance Manager", "company": "Agency: Blue Recruit (employer not named)"})
    assert out[1][1] == "acme group | head of fpa | birmingham"          # the example in log-sheet.md
    assert out[2][1] == "agency:blue recruit | finance manager | birmingham"
    out, _ = filtered(tmp_path, {"town": "Burton-on-Trent"})
    assert out[1][1].endswith("| burton")                                # as existing logs have it


def test_duplicates_keep_the_fullest_and_the_newest_date(tmp_path):
    out, text = filtered(tmp_path,
                         {"company": "Acme Ltd", "pay": "", "days": "", "posted": "2026-12-21"},
                         {"company": "Acme plc", "title": "Senior Head of Finance", "posted": "2026-11-01"},
                         {"company": "Acme", "town": "Leeds"},
                         {"company": ""}, {"company": ""})
    assert "SAME 1=2" in text
    assert set(out) == {2, 3, 4, 5}                                      # another town, and no company: not merged
    assert out[2][0] == "KEEP"                                           # the newer date counts
    assert "5 read, 1 duplicates, 0 already seen, 0 ruled out, 4 kept" in text


def test_preferences_are_read_and_fixed(tmp_path):
    out, text = filtered(tmp_path, {"pay": "£55,000"}, **{"Minimum salary": "60", "Shortlist size": "50"})
    assert out[1][2] == "Salary below minimum"
    assert "Minimum salary: 60 read as 60000" in text and "Shortlist size: 50 changed to 10" in text


@pytest.mark.parametrize("line, message", [
    ("1|Head of Finance|Acme", "line 1 has 3 fields"),
    ("x|Head|Acme|||||||", "isn't a new listing number"),
    ("4|Head|Acme|||||||distant", "listing 4 has an unknown flag: distant"),
])
def test_malformed_listings(tmp_path, line, message):
    path = tmp_path / "listings.txt"
    path.write_text(line + "\n", encoding="utf-8")
    proc = run(tmp_path, "filter", "--prefs", write_prefs(tmp_path), "--listings", path)
    assert proc.returncode != 0 and message in proc.stderr


# ---------------------------------------------------------------- the job log

def write_log(tmp_path, shortlisted=(), reviewed=()):
    """A small .xlsx laid out as Google Sheets writes it. Rows: date, title, company, town, status or key."""
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    strings = []

    def sheet(headers, rows):
        out = ""
        for r, row in enumerate([headers, *rows], 1):
            out += f'<row r="{r}">'
            for col, value in zip("ABCDE", row):
                if isinstance(value, int):
                    out += f'<c r="{col}{r}"><v>{value}</v></c>'
                elif value:
                    strings.append(value)
                    out += f'<c r="{col}{r}" t="s"><v>{len(strings) - 1}</v></c>'
            out += "</row>"
        return f"<worksheet {ns}><sheetData>{out}</sheetData></worksheet>"

    first = sheet(["Date found", "Job title", "Company", "Location", "Status"], shortlisted)
    second = sheet(["Date found", "Job title", "Company", "Location", "Job key"], reviewed)
    path = tmp_path / "job-log.xlsx"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/workbook.xml", f'<workbook {ns} xmlns:r="{rel}"><sheets><sheet name="Shortlisted" sheetId="1" '
                                      'r:id="a"/><sheet name="Reviewed" sheetId="2" r:id="b"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", '<Relationships><Relationship Id="a" Target="worksheets/sheet1.xml"/>'
                                                 '<Relationship Id="b" Target="worksheets/sheet2.xml"/></Relationships>')
        z.writestr("xl/worksheets/sheet1.xml", first)
        z.writestr("xl/worksheets/sheet2.xml", second)
        z.writestr("xl/sharedStrings.xml",
                   f"<sst {ns}>" + "".join(f"<si><t>{escape(x)}</t></si>" for x in strings) + "</sst>")
    return path


def test_jobs_in_the_log_are_seen(tmp_path):
    log = write_log(tmp_path,
                    [["2026-12-10", "Head of FP&A", "Acme Ltd", "Stratford-upon-Avon", ""],
                     ["2026-08-01", "Finance Director", "Agency: Blue Recruit (employer not named)", "Leeds", "Rejected"],
                     ["2026-10-01", "Finance Director", "Oldco", "Leeds", ""]],
                    [[46369, "Controller", "Farm Foods", "Starbeck, Harrogate", "k"],          # a date typed as a date
                     ["2026-12-20", "Controller", "Backagain", "Leeds", ""]])
    out, text = filtered(tmp_path,
                         {"title": "Head of FP&A", "company": "Acme", "town": "Stratford upon Avon", "pay": "£1,000 a year"},
                         {"title": "Finance Director", "company": "Blue Recruit", "town": "Leeds", "flags": "agency"},
                         {"title": "Controller", "company": "Farm Foods Limited", "town": "Harrogate"},
                         {"title": "Finance Director", "company": "Oldco", "town": "Leeds"},          # past 30 days
                         {"title": "Controller", "company": "Backagain", "town": "Leeds"},            # blank key
                         {"title": "Head of Tax", "company": "Acme", "town": "Stratford-upon-Avon"},
                         log=log)
    assert [n for n in range(1, 7) if f"SEEN {n} |" in text] == [1, 2, 3]
    assert set(out) == {4, 5, 6} and all(v[0] == "KEEP" and "maybe" not in v[2] for v in out.values())


def test_same_job_in_a_different_or_vague_place_is_only_flagged(tmp_path):
    log = write_log(tmp_path, [["2026-12-10", "Controller", "Acme", "West Bromwich", ""]])
    out, text = filtered(tmp_path, {"title": "Controller", "company": "Acme", "town": "West Midlands"},
                         {"title": "Controller", "company": "Acme", "town": "Coventry"}, log=log)
    assert "SEEN" not in text
    assert "maybe in the log: 2026-12-10 Shortlisted, West Bromwich" in out[1][2]
    assert "maybe the same job as 2" in out[1][2] and "maybe the same job as 1" in out[2][2]


def test_shortened_company_name_is_flagged(tmp_path):
    log = write_log(tmp_path, [["2026-12-10", "Controller", "Farm Foods Fresh Produce", "Leeds", ""]])
    out, text = filtered(tmp_path, {"title": "Controller", "company": "Farm Foods", "town": "Leeds"},
                         {"title": "Controller", "company": "Farm", "town": "York"},
                         {"title": "Controller", "company": "Farmhouse", "town": "Leeds"}, log=log)
    assert "SEEN" not in text and "maybe in the log" in out[1][2] and "maybe the same job as 2" in out[1][2]
    assert "maybe" not in out[3][2]


def test_log_as_a_list_of_keys(tmp_path):
    keys = tmp_path / "seen.txt"
    keys.write_text("acme | head of finance | birmingham\nagency:blue recruit | controller | leeds\n", encoding="utf-8")
    out, text = filtered(tmp_path, {"company": "Acme Ltd"},
                         {"company": "Agency: Blue Recruit", "title": "Controller", "town": "Leeds"}, {"company": "Other"},
                         log=keys)
    assert "SEEN 1 |" in text and "SEEN 2 |" in text and set(out) == {3}


def test_wrong_file_as_the_log(tmp_path):
    path = tmp_path / "other.xlsx"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("a.txt", "x")
    listings = tmp_path / "listings.txt"
    listings.write_text("1|Head|Acme|||||||\n", encoding="utf-8")
    proc = run(tmp_path, "filter", "--prefs", write_prefs(tmp_path), "--listings", listings, "--log", path)
    assert proc.returncode != 0 and "ERROR" in proc.stderr


# ---------------------------------------------------------------- scores

TOP = {"essential": ["direct"], "desirable": [], "dealbreaker": "", "title": "same", "place": "near",
       "pattern": "stated", "level": "match", "posted": "2026-12-18"}


def scored(tmp_path, *jobs, args=(), **prefs):
    path = tmp_path / "grades.json"
    path.write_text(json.dumps({"jobs": [{"n": i, **TOP, **j} for i, j in enumerate(jobs, 1)]}), encoding="utf-8")
    proc = run(tmp_path, "score", "--prefs", write_prefs(tmp_path, **prefs), "--jobs", path, *args)
    assert proc.returncode == 0, proc.stderr
    rows = [[c.strip() for c in line.split(" | ")] for line in proc.stdout.splitlines() if " | " in line]
    return {int(r[0]): (int(r[1]), r[2], r[3]) for r in rows}, [int(r[0]) for r in rows], proc.stdout


def test_full_marks(tmp_path):
    out, _, _ = scored(tmp_path, {})
    assert out[1] == (100, "Experience 40/40 · Title 25/25 · Location 20/20 · Level and pay 15/15", "SHORTLIST 1")


def test_parts_always_add_up_and_totals_round_down(tmp_path):
    grades = ["direct", "dated", "adjacent", "none"]
    jobs = [{"essential": [a, b, "direct"], "desirable": [c], "title": t, "place": p, "pattern": s, "level": lv}
            for a in grades for b in grades for c in grades[:2]
            for t, p, s, lv in (("one level", "near", "not stated", "match, no pay"),
                                ("related", "within", "stated", "off"), ("same", "extra", "not stated", "match"))]
    out, _, _ = scored(tmp_path, *jobs, **{"Weight - experience fit": "37", "Weight - job title match": "28"})
    for score, line, _ in out.values():
        parts = [x.rsplit(" ", 1)[1].split("/") for x in line.split(" · ")]
        assert sum(int(got) for got, _ in parts) == score
        assert all(int(got) <= int(most) for got, most in parts)
    # experience 4/6 = 26.67, title 17.5, location 14, level 10.5 = 68.67
    out, _, _ = scored(tmp_path, {"essential": ["direct", "direct", "none"], "title": "one level", "place": "within",
                                  "level": "match, no pay"})
    assert out[1][0] == 68


def test_just_under_the_threshold_is_not_rounded_up(tmp_path):
    # experience 31.6 (0.79) + title 17.5 + location 10 + level 10.5 = 69.6
    ev = {"essential": ["direct"] * 13 + ["adjacent"] * 7, "title": "one level", "place": "region",
          "level": "match, no pay"}
    out, _, _ = scored(tmp_path, ev)
    assert out[1][0] == 69 and out[1][2] == "Below threshold (69)"


@pytest.mark.parametrize("place, pattern, points", [
    ("remote", "", 20), ("near", "stated", 20), ("within", "stated", 14), ("extra", "stated", 6),
    ("region", "stated", 10), ("near", "not stated", 12), ("within", "not stated", 8),
    ("extra", "not stated", 6), ("region", "not stated", 10)])
def test_location_points(tmp_path, place, pattern, points):
    out, _, _ = scored(tmp_path, {"place": place, "pattern": pattern})
    assert f"Location {points}/20" in out[1][1]


def test_dealbreaker_is_capped(tmp_path):
    out, _, _ = scored(tmp_path, {"dealbreaker": "ACA not held"})
    assert out[1][0] == 60 and "Experience 20/40" in out[1][1]
    assert "(capped at 60: ACA not held)" in out[1][1] and out[1][2] == "Below threshold (60)"


def test_experience_minimum_follows_the_threshold(tmp_path):
    weak = {"essential": ["direct", "none", "none", "none"]}                    # 10/40, 70 in all
    half = {"essential": ["direct", "none"]}                                    # 20/40, 80 in all
    out, _, _ = scored(tmp_path, weak, half)
    assert out[1][0] == 70 and out[1][2] == "Not enough matching experience (10/40)"
    assert out[2][2] == "Not enough matching experience (20/40)"
    out, _, _ = scored(tmp_path, weak, half, **{"Score threshold": "55"})
    assert out[1][2].startswith("Not enough") and out[2][2] == "SHORTLIST 1"
    zero = {"Weight - experience fit": "0", "Weight - job title match": "65"}
    out, _, _ = scored(tmp_path, weak, **zero)
    assert out[1][2] == "SHORTLIST 1" and "Experience" not in out[1][1]


def test_order_ties_and_shortlist_size(tmp_path):
    jobs = [{"posted": "2026-12-10"}, {"posted": "2026-12-20"}, {"level": "off"}, {}, {}, {"title": "related"}]
    out, order, _ = scored(tmp_path, *jobs)
    assert order[0] == 2 and order.index(1) == 3                                # newest first on a tie
    assert out[6][2] == f"Passed, but over your shortlist size ({out[6][0]})"
    out, _, _ = scored(tmp_path, *jobs, args=("--size", 1))
    assert sum(v[2].startswith("SHORTLIST") for v in out.values()) == 1


def test_test_run_fallback(tmp_path):
    job = {"essential": ["direct", "none"], "title": "one level", "place": "region"}   # 20 + 17.5 + 10 + 15 = 62
    out, _, _ = scored(tmp_path, job)
    assert out[1][2] == "Below threshold (62)"
    out, _, _ = scored(tmp_path, job, args=("--test",))
    assert out[1][2] == "SHORTLIST 1 (below threshold, test run)"


def test_weights_are_scaled(tmp_path):
    _, _, text = scored(tmp_path, {}, **{"Weight - experience fit": "10", "Weight - job title match": "10",
                                         "Weight - location and work pattern": "10", "Weight - seniority and salary": "5"})
    assert "scaled to 29/29/28/14" in text                                      # as in scoring-explained.md


@pytest.mark.parametrize("change, message", [
    ({"essential": ["strong"]}, "job 1: essential is 'strong'"), ({"title": "close"}, "job 1: title is 'close'"),
    ({"place": "far"}, "job 1: place is 'far'"), ({"pattern": ""}, "job 1: pattern is ''"),
    ({"essential": []}, "job 1: no requirements were graded")])
def test_bad_grades_are_refused(tmp_path, change, message):
    path = tmp_path / "grades.json"
    path.write_text(json.dumps({"jobs": [{"n": 1, **TOP, **change}]}), encoding="utf-8")
    proc = run(tmp_path, "score", "--prefs", write_prefs(tmp_path), "--jobs", path)
    assert proc.returncode != 0 and message in proc.stderr
