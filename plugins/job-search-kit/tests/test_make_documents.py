"""make_documents.py: the CV and cover letter layout engine."""
import json

import pytest

import make_documents as md
from conftest import run_script, para_texts, needs_office, HAS_OFFICE


def real_issues(issues):
    """Without LibreOffice the page count can't be checked; that note isn't a fault in the document."""
    return [i for i in issues if HAS_OFFICE or not i.startswith("pages_unknown")]


# ---------- placeholder filling ----------

def test_fill_all_values():
    assert md.fill("{title}, {company}", {"title": "FM", "company": "Acme"}) == "FM, Acme"


def test_fill_drops_separator_next_to_empty_value():
    assert md.fill("{location} | {phone} | {email}", {"location": "Leeds", "email": "a@b.com"}) == "Leeds | a@b.com"
    assert md.fill("{location} | {phone}", {"location": "Leeds"}) == "Leeds"
    assert md.fill(", {company}", {"company": ""}) == ""
    assert md.fill(", {company}", {"company": "Acme"}) == ", Acme"


def test_fill_conditional():
    assert md.fill("{?linkedin: | }", {"linkedin": "x"}) == " | "
    assert md.fill("{?linkedin: | }", {}) == ""


def test_fill_plain_text_unchanged():
    assert md.fill("No placeholders", {}) == "No placeholders"


@pytest.mark.parametrize("pattern,expected", [("Mon YYYY", "Mar 2021"), ("Month YYYY", "March 2021"),
                                              ("MM/YYYY", "03/2021"), ("YYYY", "2021")])
def test_fmt_date(pattern, expected):
    assert md.fmt_date([2021, 3], pattern) == expected


def test_fmt_date_year_only_and_missing():
    assert md.fmt_date([2019, None], "Mon YYYY") == "2019"
    assert md.fmt_date(None, "Mon YYYY") == ""


def test_role_values(history):
    mp = {"date_format": "Mon YYYY", "date_separator": " – ", "present_word": "Present", "years_separator": "–"}
    v = md.role_values(history["roles"][0], mp)
    assert v["dates"] == "Mar 2021 – Present"
    assert v["years"] == "2021–Present"
    v = md.role_values(history["roles"][1], mp)
    assert v["dates"] == "Jun 2016 – Feb 2021" and v["years"] == "2016–2021"


def test_safe_name():
    assert md.safe_name('A/B: "CV"?') == "AB CV"


# ---------- full mode (the default tailored CV) ----------

def test_full_mode_keeps_whole_current_cv(history):
    n, problems = md.normalise_full({"mode": "full"}, history)
    assert problems == []
    assert [r["id"] for r in n["roles"]] == ["r1", "r2"]                    # one-line role goes to earlier
    assert n["earlier"] == ["r3"]
    assert [b["id"] for b in n["roles"][0]["bullets"]] == ["r1b1", "r1b2"]   # r1b3 isn't on the current CV
    assert n["skills"] == history["skills_current"]


def test_full_mode_moves_and_skill_order(history):
    n, problems = md.normalise_full({"mode": "full", "moves": {"r1": ["r1b2"]},
                                     "skills_order": ["Power BI", "FP&A"]}, history)
    assert problems == []
    assert [b["id"] for b in n["roles"][0]["bullets"]] == ["r1b2", "r1b1"]
    assert n["skills"][:2] == ["Power BI", "FP&A"]
    assert set(n["skills"]) == set(history["skills_current"])              # nothing dropped


def test_full_mode_limits_moves_to_two(history):
    _, problems = md.normalise_full({"mode": "full", "moves": {"r1": ["r1b2", "r1b1", "r1b3"]}}, history)
    assert any(p.startswith("too_many_moves") for p in problems)


def test_full_mode_rejects_older_content_not_asked_for(history):
    _, problems = md.normalise_full({"mode": "full", "rewordings": {"r1b3": "Led an ERP move."},
                                     "skills_order": ["SQL"]}, history)
    assert sum(p.startswith("older_content_used") for p in problems) == 2


def test_full_mode_include_adds_older_content(history):
    n, problems = md.normalise_full({"mode": "full", "include": ["r1b3", "SQL"]}, history)
    assert problems == []
    assert "r1b3" in [b["id"] for b in n["roles"][0]["bullets"]]
    assert "SQL" in n["skills"]


def test_rewording_may_use_its_own_numbers(history):
    n, _ = md.normalise_full({"mode": "full", "rewordings": {"r1b1": "Halved month-end close, 10 days to 5."}},
                             history)
    assert md.full_mode_checks(n, history) == []


def test_rewording_with_invented_number_is_flagged(history):
    n, _ = md.normalise_full({"mode": "full", "rewordings": {"r1b1": "Cut month-end close by 70%."}}, history)
    issues = md.full_mode_checks(n, history)
    assert len(issues) == 1 and issues[0].startswith("number_not_in_this_bullet: r1b1")


def test_number_from_another_bullet_is_flagged(history):
    # 40 is real, but belongs to r1b2, not r1b1
    n, _ = md.normalise_full({"mode": "full", "rewordings": {"r1b1": "Cut close for 40 budget holders."}}, history)
    assert md.full_mode_checks(n, history)


def test_profile_with_invented_number_is_flagged(history):
    n, _ = md.normalise_full({"mode": "full", "profile": "Finance manager with 15 years in FP&A."}, history)
    assert any(i.startswith("number_not_on_current_cv") for i in md.full_mode_checks(n, history))


# ---------- end-to-end builds ----------

def build(workdir, jobs, *extra):
    (workdir / "jobs.json").write_text(json.dumps(jobs), encoding="utf-8")
    return run_script("make_documents.py", "--workdir", workdir, "--jobs", workdir / "jobs.json",
                      "--preview", "none", *extra)


def test_sample_build_lays_out_cv_in_order(workdir):
    out = run_script("make_documents.py", "--workdir", workdir, "--sample", "--preview", "none")
    cv = next(d for d in out["documents"] if d["kind"] == "cv")
    assert real_issues(cv["issues"]) == []
    texts = [t for t in para_texts(cv["file"]) if t]
    assert texts[:2] == ["Alex Sample",
                         "Leeds | 07700 900123 | alex.sample@example.com | linkedin.com/in/alexsample"]
    order = ["PROFILE", "KEY SKILLS", "CAREER HISTORY", "EARLIER CAREER", "QUALIFICATIONS", "EDUCATION",
             "ADDITIONAL INFORMATION"]
    assert [t for t in texts if t in order] == order
    assert "Finance Manager, Northwind Retail, Leeds\tMar 2021 – Present" in texts
    assert "Audit Associate, Fabrikam LLP (2012–2016)" in texts
    assert "FP&A | Power BI | Budgeting | Stakeholder management" in texts
    assert "Led migration to a new ERP system." not in texts                  # not on current CV
    assert not any("[" in t and "]" in t for t in texts)                      # no leftover theme tags


def test_sample_build_makes_letter(workdir):
    out = run_script("make_documents.py", "--workdir", workdir, "--sample", "--preview", "none")
    letter = next(d for d in out["documents"] if d["kind"] == "letter")
    assert letter["issues"] == []
    texts = para_texts(letter["file"])
    assert texts[0] == "Alex Sample"
    for line in ("Dear Hiring Manager,", "Yours sincerely,", "Sample Company Ltd"):
        assert line in texts
    assert "Cut month-end close from 10 to 5 days." in texts                 # bullets in the body


def test_tailored_cv_applies_rewording_and_moves(workdir):
    jobs = {"jobs": [{"id": "job1", "cv": {"mode": "full", "filename": "Alex Sample CV - FM - Acme",
                                           "rewordings": {"r2b2": "Worked with 6 site managers to set budgets."},
                                           "moves": {"r2": ["r2b2"]}}}]}
    out = build(workdir, jobs)
    doc = out["documents"][0]
    assert real_issues(doc["issues"]) == []
    texts = para_texts(doc["file"])
    i = texts.index("Worked with 6 site managers to set budgets.")
    assert texts[i + 1] == "Found £200k of annual cost savings in logistics."
    assert doc["file"].endswith("Alex Sample CV - FM - Acme.docx")


def test_tailored_cv_reports_invented_number(workdir):
    jobs = {"jobs": [{"id": "job1", "cv": {"mode": "full", "filename": "x",
                                           "rewordings": {"r2b1": "Found £900k of savings."}}}]}
    doc = build(workdir, jobs)["documents"][0]
    assert any(i.startswith("number_not_in_this_bullet") for i in doc["issues"])
    assert build(workdir, jobs)["all_clear"] is False


def test_missing_template_is_reported_not_crashed(workdir):
    (workdir / "letter_map.json").unlink()
    jobs = {"jobs": [{"id": "j", "letter": {"filename": "L", "body": ["Hi."]}}]}
    doc = build(workdir, jobs)["documents"][0]
    assert doc["issues"][0].startswith("missing_template")


def test_missing_history_exits(tmp_path):
    proc = run_script("make_documents.py", "--workdir", tmp_path, "--sample", check=False)
    assert proc.returncode != 0 and "cv_history.json" in proc.stderr


@needs_office
def test_page_count_and_pdf(workdir):
    out = run_script("make_documents.py", "--workdir", workdir, "--sample", "--preview", "none", "--pdf")
    for d in out["documents"]:
        assert isinstance(d["pages"], int) and d["pages"] >= 1
        assert d["pdf"].endswith(".pdf")
    letter = next(d for d in out["documents"] if d["kind"] == "letter")
    assert letter["pages"] == 1
