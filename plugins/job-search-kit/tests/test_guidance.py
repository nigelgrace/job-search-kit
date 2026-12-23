"""Checks on the written guidance: things that would break a run if two files disagreed."""
import os
import re

from conftest import HERE

ROOT = os.path.dirname(HERE)


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def guidance():
    for folder in ("shared", "skills"):
        for base, _, names in os.walk(os.path.join(ROOT, folder)):
            for name in names:
                if name.endswith(".md"):
                    with open(os.path.join(base, name), encoding="utf-8") as fh:
                        yield name, base, fh.read()


def test_every_preference_is_documented():
    template = read("templates", "Preferences.txt").split("== JOB SOURCES ==")[0]
    labels = re.findall(r"^(?!Help:|How to edit)([A-Z][^:\n]+):", template, re.M)
    assert len(labels) > 25
    table = read("shared", "preferences-format.md").lower()
    for label in labels:
        words = label.lower()
        for prefix in ("weight - ", "excluded "):                # these share a row
            if words.startswith(prefix):
                assert prefix.strip(" -") in table
                words = words[len(prefix):]
        assert words in table, label


def test_log_columns_have_no_gaps():
    section = read("shared", "log-sheet.md").split("## Tab `Reviewed`")[0]
    assert re.findall(r"^\| ([A-Z]) \|", section, re.M) == list("ABCDEFGHIJKLMNOPQRSTUVWXY")
    assert "Y `Follow-up date`" in read("shared", "log-upgrades.md")


def test_connector_names_are_not_fixed():
    for name, _, text in guidance():
        assert not re.search(r"mcp__(Gmail|Google_\w+)__", text), name


def test_files_mentioned_exist():
    known = {n for folder in ("shared", "skills", "scripts", "templates") for _, _, names in
             os.walk(os.path.join(ROOT, folder)) for n in names}
    for name, _, text in guidance():
        for ref in re.findall(r"`(?:[\w./-]*/)?([\w-]+\.(?:md|py))`", text):
            assert ref in known, f"{name} mentions {ref}"


def test_grades_in_the_guidance_match_the_script():
    import score_jobs
    text = read("shared", "scoring.md")
    for table in (score_jobs.TITLE, score_jobs.LEVEL, score_jobs.PLACE, score_jobs.PLACE["stated"]):
        for value in table:
            assert f"`{value}`" in text, value
    for value in score_jobs.EVIDENCE:
        assert f"**{value}**" in text, value
