import json
import os

import docx
from docx.oxml.ns import qn

import build_docx
from conftest import run_script, para_texts
import make_fixtures


def build(tmp_path, blocks):
    idx = make_fixtures.make_cv_template(tmp_path / "t.docx")
    spec = {"prototypes": idx, "blocks": blocks}
    (tmp_path / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
    run_script("build_docx.py", tmp_path / "t.docx", tmp_path / "spec.json", tmp_path / "out.docx")
    return docx.Document(str(tmp_path / "out.docx"))


def runs(p):
    return [(r.text, bool(r.bold), bool(r.italic)) for r in p.runs]


def test_keep_and_replace_text(tmp_path):
    d = build(tmp_path, [{"proto": "name", "segments": ["Alex Sample"]},
                         {"proto": "spacer", "keep": True},
                         {"proto": "bullet", "segments": ["Cut costs by 10%."]}])
    texts = [p.text for p in d.paragraphs]
    assert texts == ["Alex Sample", "", "Cut costs by 10%."]
    assert d.paragraphs[0].runs[0].bold is True                 # name formatting kept
    assert d.paragraphs[2].style.name == "List Bullet"          # bullet style kept


def test_segments_keep_each_groups_formatting(tmp_path):
    d = build(tmp_path, [{"proto": "role_header", "segments": ["Finance Manager", ", Acme, Leeds", "2021 – Present"]}])
    p = d.paragraphs[0]
    assert p.text == "Finance Manager, Acme, Leeds\t2021 – Present"
    assert runs(p)[0] == ("Finance Manager", True, False)
    assert runs(p)[-1] == ("2021 – Present", False, True)


def test_missing_segments_remove_groups_and_separator(tmp_path):
    d = build(tmp_path, [{"proto": "role_header", "segments": ["Finance Manager"]}])
    assert d.paragraphs[0].text == "Finance Manager"             # no trailing tab left behind


def test_extra_segments_join_last_group(tmp_path):
    d = build(tmp_path, [{"proto": "body", "segments": ["One", "Two", "Three"]}])
    assert d.paragraphs[0].text == "One Two Three"


def test_tab_and_line_break(tmp_path):
    d = build(tmp_path, [{"proto": "body", "segments": ["Left\tRight\nNext line"]}])
    r = d.paragraphs[0].runs[0]._r
    assert r.find(qn("w:tab")) is not None and r.find(qn("w:br")) is not None


def test_page_setup_survives(tmp_path):
    d = build(tmp_path, [{"proto": "name", "segments": ["X"]}])
    src = docx.Document(str(tmp_path / "t.docx"))
    assert d.sections[0].left_margin == src.sections[0].left_margin


def test_fill_paragraph_with_no_segments_empties_it(tmp_path):
    make_fixtures.make_cv_template(tmp_path / "t.docx")
    d = docx.Document(str(tmp_path / "t.docx"))
    p = d.paragraphs[0]._p
    build_docx.fill_paragraph(p, [])
    assert "".join(t.text or "" for t in p.iter(qn("w:t"))) == ""


def test_link_target():
    assert build_docx.link_target("a.b@example.com").startswith("mailto:")
    assert build_docx.link_target("linkedin.com/in/x").startswith("https://")


def test_slim_keeps_content(tmp_path):
    make_fixtures.make_cv_template(tmp_path / "t.docx")
    before_text = para_texts(tmp_path / "t.docx")
    out = run_script("build_docx.py", "--slim", tmp_path / "t.docx")
    assert out["bytes_after"] <= out["bytes_before"]
    assert out["bytes_after"] == os.path.getsize(tmp_path / "t.docx")
    assert para_texts(tmp_path / "t.docx") == before_text


def test_wrong_arguments_exit_nonzero(tmp_path):
    proc = run_script("build_docx.py", "only-one-arg", check=False)
    assert proc.returncode != 0
