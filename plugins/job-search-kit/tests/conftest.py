"""Shared fixtures for the Job Search Kit script tests.

Run from the plugin folder with:  python3 -m pytest tests
Needs python-docx and pytest. Tests that need LibreOffice (page counts, PDFs) are skipped without it.
"""
import json
import os
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
FIXTURES = os.path.join(HERE, "fixtures")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, HERE)

import make_fixtures  # noqa: E402

TODAY = "2026-12-12"
HAS_OFFICE = bool(shutil.which("soffice") or shutil.which("libreoffice"))
needs_office = pytest.mark.skipif(not HAS_OFFICE, reason="LibreOffice is not installed")


def run_script(name, *args, check=True):
    """Run a script the way the skills do (python3 -I) and return parsed JSON from stdout, if any."""
    proc = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, name), *map(str, args)],
                          capture_output=True, text=True, timeout=300)
    if check and proc.returncode != 0:
        raise AssertionError(f"{name} failed ({proc.returncode}):\n{proc.stderr}\n{proc.stdout}")
    try:
        return json.loads(proc.stdout)
    except ValueError:
        return proc


def para_texts(path):
    import docx
    return [p.text for p in docx.Document(str(path)).paragraphs]


@pytest.fixture
def history_txt():
    return os.path.join(FIXTURES, "cv_history_sample.txt")


@pytest.fixture
def history(tmp_path, history_txt):
    """Parsed sample CV History (cv_history.json contents) in tmp_path."""
    run_script("parse_cv_history.py", history_txt, tmp_path, "--today", TODAY)
    with open(tmp_path / "cv_history.json", encoding="utf-8") as fh:
        return json.load(fh)


@pytest.fixture
def workdir(tmp_path, history):
    """A complete make_documents.py work folder: history, CV template, letter template and both maps."""
    idx = make_fixtures.make_cv_template(tmp_path / "cv_template.docx")
    shutil.copy(tmp_path / "cv_template.docx", tmp_path / "letter_template.docx")
    (tmp_path / "cv_map.json").write_text(json.dumps(make_fixtures.cv_map(idx)), encoding="utf-8")
    (tmp_path / "letter_map.json").write_text(json.dumps(make_fixtures.letter_map(idx)), encoding="utf-8")
    return tmp_path


@pytest.fixture
def unfriendly_cv(tmp_path):
    path = tmp_path / "unfriendly.docx"
    make_fixtures.make_unfriendly_cv(path)
    return path
