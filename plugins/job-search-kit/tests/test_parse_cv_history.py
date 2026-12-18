import json

import make_fixtures
from conftest import TODAY, run_script


def test_summary_counts(tmp_path, history_txt):
    out = run_script("parse_cv_history.py", history_txt, tmp_path, "--today", TODAY)
    assert out["roles"] == 3
    assert out["bullets"] == 6
    assert out["current_cv_bullets"] == 4
    assert out["warnings"] == []
    assert (tmp_path / "cv_history.json").exists()
    assert (tmp_path / "cv_digest.txt").exists()


def test_contact_and_profile(history):
    c = history["contact"]
    assert c["full_name"] == "Alex Sample"
    assert c["email"] == "alex.sample@example.com"
    assert history["profile"].startswith("Finance manager with ten years")
    assert history["profile_earlier"] == ["Qualified accountant with a background in audit."]


def test_stable_ids_newest_first(history):
    assert [r["id"] for r in history["roles"]] == ["r1", "r2", "r3"]
    assert [b["id"] for b in history["roles"][0]["bullets"]] == ["r1b1", "r1b2", "r1b3"]
    assert history["roles"][0]["bullets"][0]["alts"][0]["id"] == "r1b1a1"


def test_current_markers(history):
    r1 = history["roles"][0]
    assert [b["on_cv"] for b in r1["bullets"]] == [True, True, False]
    assert r1["bullets"][0]["tags"] == ["FP&A"]
    assert "[" not in r1["bullets"][0]["text"]          # theme tags are stripped from the text
    assert history["skills_current"] == ["FP&A", "Power BI", "Budgeting", "Stakeholder management"]
    assert history["skills_other"] == ["SQL", "Audit"]
    assert history["roles"][2]["shown_as"] == "one line"
    assert history["current_markers"] > 0


def test_dates(history):
    r1, r2 = history["roles"][:2]
    assert r1["current"] is True and r1["start_ym"] == [2021, 3] and r1["end_ym"] is None
    assert r2["current"] is False and r2["end_ym"] == [2021, 2]


def test_digest_cites_ids(tmp_path, history_txt):
    run_script("parse_cv_history.py", history_txt, tmp_path, "--today", TODAY)
    digest = (tmp_path / "cv_digest.txt").read_text(encoding="utf-8")
    assert "r1b1 [FP&A] Cut month-end close" in digest
    assert "also r1b1a1:" in digest
    assert "not on current CV" in digest


def test_old_roles_become_earlier_career(tmp_path, history_txt):
    # 20 years on, every role ended more than 12 years ago except the current one
    out = run_script("parse_cv_history.py", history_txt, tmp_path, "--today", "2040-01-01")
    assert set(out["earlier_career_roles"]) >= {"r3"}
    data = json.loads((tmp_path / "cv_history.json").read_text(encoding="utf-8"))
    assert data["roles"][0]["earlier"] is False      # a current role is never earlier career


def test_bad_date_and_missing_name_warn(tmp_path, history_txt):
    text = open(history_txt, encoding="utf-8").read()
    text = text.replace("Start: Jun 2016", "Start: sometime").replace("Full name: Alex Sample", "Full name:")
    src = tmp_path / "broken.txt"
    src.write_text(text, encoding="utf-8")
    out = run_script("parse_cv_history.py", src, tmp_path / "out", "--today", TODAY)
    joined = " ".join(out["warnings"]).lower()
    assert "sometime" in joined
    assert "full name is missing" in joined


def test_missing_email_and_phone_warn(tmp_path, history_txt):
    text = open(history_txt, encoding="utf-8").read()
    text = text.replace("Email: alex.sample@example.com", "Email:").replace("Phone: 07700 900123", "Phone:")
    src = tmp_path / "no_contact.txt"
    src.write_text(text, encoding="utf-8")
    out = run_script("parse_cv_history.py", src, tmp_path / "out", "--today", TODAY)
    joined = " ".join(out["warnings"])
    assert "Email is missing" in joined and "Phone is missing" in joined


def test_two_present_roles_warn(tmp_path, history_txt):
    text = open(history_txt, encoding="utf-8").read().replace("End: Feb 2021", "End: Present")
    src = tmp_path / "two.txt"
    src.write_text(text, encoding="utf-8")
    out = run_script("parse_cv_history.py", src, tmp_path / "out", "--today", TODAY)
    assert any("more than one role is marked present" in w.lower() for w in out["warnings"])


def test_escaped_copy_gives_same_digest(tmp_path, history_txt):
    src = tmp_path / "escaped.txt"
    make_fixtures.make_escaped_history(history_txt, src)
    raw = src.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf") and b"\r\n" in raw and b"\\=\\= CONTACT" in raw
    clean = run_script("parse_cv_history.py", history_txt, tmp_path / "clean", "--today", TODAY)
    escaped = run_script("parse_cv_history.py", src, tmp_path / "escaped", "--today", TODAY)
    for name in ("cv_digest.txt", "cv_history.json"):
        assert (tmp_path / "escaped" / name).read_bytes() == (tmp_path / "clean" / name).read_bytes()
    assert escaped["escapes_removed"] > 0
    assert any("escaped characters" in w for w in escaped["warnings"])
    assert clean["escapes_removed"] == 0
    assert clean["warnings"] == []


def test_empty_template_parses(tmp_path):
    import os
    from conftest import SCRIPTS
    blank = os.path.join(os.path.dirname(SCRIPTS), "templates", "CV History.txt")
    out = run_script("parse_cv_history.py", blank, tmp_path, "--today", TODAY)
    assert out["roles"] == 0
