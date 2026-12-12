import docx

from conftest import run_script, para_texts


def test_fixes_layout_problems(tmp_path, unfriendly_cv):
    out_path = tmp_path / "safe.docx"
    out = run_script("make_ats_template.py", unfriendly_cv, out_path)
    assert out["output"] == str(out_path)
    assert len(out["changes"]) == 3
    assert out["could_not_convert"] == []

    d = docx.Document(str(out_path))
    assert d.tables == []                                       # layout table flattened
    assert not "".join(p.text for p in d.sections[0].header.paragraphs).strip()   # header emptied
    texts = para_texts(out_path)
    assert any("jane@example.com" in t for t in texts)          # contact moved into the body
    assert "Finance Manager, Acme Ltd\t2020 – Present" in texts  # table row became one tabbed line
    assert not any("" in t for t in texts)                # icon removed


def test_result_has_no_high_or_medium_layout_issues(tmp_path, unfriendly_cv):
    run_script("make_ats_template.py", unfriendly_cv, tmp_path / "safe.docx")
    out = run_script("ats_check.py", tmp_path / "safe.docx")
    codes = {i["code"] for i in out["issues"] if i["severity"] in ("high", "medium")}
    assert codes <= {"nonstandard_heading"}                     # headings are the user's choice, not converted
    heading_issue = next(i for i in out["issues"] if i["code"] == "nonstandard_heading")
    assert "Jane Template" not in heading_issue["detail"]       # the name isn't mistaken for a heading


def test_original_file_untouched(tmp_path, unfriendly_cv):
    before = unfriendly_cv.read_bytes()
    run_script("make_ats_template.py", unfriendly_cv, tmp_path / "safe.docx")
    assert unfriendly_cv.read_bytes() == before


def test_already_friendly_file_changes_nothing(tmp_path):
    import make_fixtures
    make_fixtures.make_cv_template(tmp_path / "t.docx")
    out = run_script("make_ats_template.py", tmp_path / "t.docx", tmp_path / "safe.docx")
    assert out["changes"] == ["Nothing needed changing."]
    assert para_texts(tmp_path / "safe.docx") == para_texts(tmp_path / "t.docx")
