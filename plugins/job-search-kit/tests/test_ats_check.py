import ats_check
from conftest import run_script, para_texts
import make_fixtures


def test_simple_template_is_friendly(tmp_path):
    make_fixtures.make_cv_template(tmp_path / "t.docx")
    out = run_script("ats_check.py", tmp_path / "t.docx")
    assert out["ats_friendly"] is True
    assert out["issues"] == []


def test_unfriendly_cv_flags(unfriendly_cv):
    out = run_script("ats_check.py", unfriendly_cv)
    sev = {i["code"]: i["severity"] for i in out["issues"]}
    assert sev["contact_in_header"] == "high"
    assert sev["layout_table"] == "high"
    assert sev["icons"] == "medium"
    assert "nonstandard_heading" in sev
    assert out["ats_friendly"] is False
    assert all(i["plain"] for i in out["issues"])       # every issue has a plain-English sentence


def test_read_test_against_history(workdir):
    run_script("make_documents.py", "--workdir", workdir, "--sample", "--preview", "none")
    cv = next((workdir / "out").glob("*CV - Sample.docx"))
    out = run_script("ats_check.py", cv, "--expect", workdir / "cv_history.json", "--map", workdir / "cv_map.json")
    assert out["read_test"]["missing"] == []
    assert out["read_test"]["out_of_order"] == []
    assert out["ats_friendly"] is True


def test_read_test_spots_missing_role(workdir):
    run_script("make_documents.py", "--workdir", workdir, "--sample", "--preview", "none")
    cv = next((workdir / "out").glob("*CV - Sample.docx"))
    import docx
    d = docx.Document(str(cv))
    for p in d.paragraphs:
        if p.text.startswith("Senior Analyst"):
            p._element.getparent().remove(p._element)
    d.save(str(cv))
    out = run_script("ats_check.py", cv, "--expect", workdir / "cv_history.json")
    assert any("Senior Analyst" in m or "Contoso" in m for m in out["read_test"]["missing"])


def test_heading_suggestion_keeps_capitals_style():
    assert ats_check.nearest_standard("EXPERIENS") == "EXPERIENCE or KEY SKILLS"
    assert ats_check.nearest_standard("My Journey") == "Experience"
    assert ats_check.nearest_standard("WHAT I BRING") == "PROFILE"


def test_contact_bits_and_pictographs():
    bits = ats_check.contact_bits("Call 07700 900123 or email a.b@example.com")
    assert bits == ["email", "phone"]
    assert ats_check.is_pictograph("☎")          # telephone symbol
    assert not ats_check.is_pictograph("A")
