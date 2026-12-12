import json

from conftest import run_script
import make_fixtures


def analyse(tmp_path, docx_path):
    out = tmp_path / "analysis.json"
    run_script("analyse_docx.py", docx_path, "--out", out)
    return json.loads(out.read_text(encoding="utf-8"))


def test_element_indexes_match_template(tmp_path):
    idx = make_fixtures.make_cv_template(tmp_path / "t.docx")
    a = analyse(tmp_path, tmp_path / "t.docx")
    els = a["elements"]
    assert [e["index"] for e in els] == list(range(len(els)))
    assert els[idx["name"]]["text"] == "Jane Template"
    assert els[idx["bullet"]]["text"] == "Achievement bullet."
    assert a["warnings"] == []


def test_format_groups_split_bold_plain_italic(tmp_path):
    idx = make_fixtures.make_cv_template(tmp_path / "t.docx")
    role = analyse(tmp_path, tmp_path / "t.docx")["elements"][idx["role_header"]]
    groups = role["format_groups"]
    assert groups[0] == {"text": "Job Title", "bold": True}
    assert groups[-1]["italic"] is True and groups[-1]["text"] == "2020 – Present"
    assert role["tab_stops"][0]["align"] == "right"


def test_lone_tab_is_a_separator_group(tmp_path):
    # build_docx keeps a whitespace-only run as a separator and gives it no segment,
    # so the analysis must not fold the tab into the text before it.
    idx = make_fixtures.make_cv_template(tmp_path / "t.docx")
    groups = analyse(tmp_path, tmp_path / "t.docx")["elements"][idx["role_header"]]["format_groups"]
    assert [g["text"] for g in groups] == ["Job Title", ", Company, Town", "\t", "2020 – Present"]
    assert groups[2]["separator"] is True
    content = [g for g in groups if not g.get("separator")]
    assert len(content) == 3          # three segments, as template-setup.md says


def test_ats_summary_included(tmp_path, unfriendly_cv):
    a = analyse(tmp_path, unfriendly_cv)
    codes = {i["code"] for i in a["ats"]["issues"]}
    assert {"contact_in_header", "layout_table"} <= codes
    assert a["ats"]["ats_friendly"] is False
    assert a["uses_tables"] is True
