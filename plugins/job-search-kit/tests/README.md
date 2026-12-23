# Tests for the Job Search Kit scripts

Run from the plugin folder:

    pip install pytest python-docx
    python3 -m pytest tests        (Windows: py -m pytest tests)

The tests build small sample CVs in Word on the fly (see `make_fixtures.py`) and use the made-up
record in `fixtures/cv_history_sample.txt`, so no real CV or personal data is needed.
`test_guidance.py` checks that the written guidance, the templates and the scripts agree with each other.
The page-count test needs LibreOffice and is skipped without it.
