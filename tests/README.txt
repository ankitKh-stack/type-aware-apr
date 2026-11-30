Tests

1. tests/test_components.py: 20 unit tests for the parts of the pipeline that need no Docker
   and no API key: Response Parser, Patch Applier, Result Classifier, Failure Info Extractor,
   Prompt Builder and feedback messages. Run from the repo root:

       .venv\Scripts\python.exe -m unittest discover -s tests -v

   run_all.bat runs them first.

2. Component self-checks that need Docker and the pyter image (no API key). Each prints the
   expected result next to the actual one:

       python -m src.validator        buggy code fails, developer fix passes (writes baseline.json)
       python -m src.classifier       developer fix -> PASS, buggy code -> SAME_FAILURE, saved C1 answer -> PASS
       python -m src.clue_runtime requests-3179     runtime-type clue for the buggy code
       python -m src.clue_static requests-3179      mypy clue (empty for requests-3179)

3. End-to-end checks that call the LLM: run.bat and run_experiment_demo.bat.

Fixtures: tests/fixtures/requests-3179/ holds the stage 1 hand-run C1 and C4 attempts (prompt,
raw answer, patched file), used by the unit tests and self-checks. tests/fixtures/toy/ is a tiny
project used to check the mypy runner.
