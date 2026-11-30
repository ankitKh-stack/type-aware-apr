# type-aware-apr

Type-aware, LLM-based automated program repair (APR) for Python type errors.

> **Status:** final deliverable (A3) of a course project, November 2026. Headline result: 146 of 150 runs found a plausible patch, 54 of 55 distinct patches were judged correct, and no condition differed significantly from the baseline C1 (the baseline was already at the ceiling). Details: `Final_Report.pdf`. How to reproduce everything: `REPRODUCIBILITY.md`.

## What this project is

Python programs often crash with type errors (for example, adding an `int` to a `str`). This project tests whether giving an LLM **type clues** helps it repair those bugs better than a plain conversational repair loop.

The tool takes a real buggy Python project, runs its failing test, sends the bug to an LLM, applies the suggested patch, reruns the tests, and feeds the result back to the LLM for another try (up to 10 tries per run).

## Type clues

- **Runtime clue:** the actual types and values of local variables when the `TypeError` happens, collected while the failing test runs.
- **Static clue:** warnings from the `mypy` type checker for the buggy function.

## Experimental conditions

| Condition | What the LLM gets |
|-----------|-------------------|
| C0 | Single-shot reference: the same first prompt, up to 10 independent tries, no conversation |
| C1 | Baseline: conversational repair loop, no type clues |
| C2 | C1 + runtime clue |
| C3 | C1 + static clue |
| C4 | C1 + both clues |

Each bug and condition pair is run 3 times.

## Setup

- **Benchmark:** bugs from [PyTER](https://github.com/kupl/PyTER), run inside Docker so each bug gets the old Python version it needs.
- **LLM:** DeepSeek (`deepseek-flash`, thinking disabled). Exact model, pricing and other settings are in `config/model_config.json` and the final report.
- **Bug set:** 10 bugs from the PyTER examples, listed in `bugs/core-set.txt`. `requests-3179` is also the sample bug used by `run.bat` and the checks.
- **Requirements:**
  - Windows: Python 3 for Windows (3.14 on both our machines), Docker Desktop and the `pyter` image. Nothing else (no bash, WSL or Unix tools).
  - Ubuntu/WSL: Python 3 (3.14), Docker and the `pyter` image.
  - About 20 GB of free disk space for the image (it is about 7.5 GB).
- **Install:**
  1. Python packages (currently `openai`, `python-dotenv` and `mypy`):
     - Windows: run `setup.bat` once. It checks python, docker and the `pyter` image, creates `.venv`, installs `requirements.txt` into it, and copies `.env.example` to `.env` if `.env` is missing.
     - Ubuntu/WSL: `python3 -m venv .venv`, then `source .venv/bin/activate`, then `python -m pip install -r requirements.txt`.
     - Always use `python -m pip`, never bare `pip` (a machine can have more than one Python).
  2. The `pyter` image: download the image `.tar` from the figshare link in the [PyTER README](https://github.com/kupl/PyTER), then run `docker import <downloaded-file>.tar pyter`.
  3. Check it worked: `docker images` should list a line starting with `pyter`.

## Layout

```
src/                 pipeline code (a Python package; run modules from the repo root with python -m src.NAME)
prompts/             prompt templates (loaded by src/prompts.py)
config/              model_config.json (model, prices and other LLM settings, read by src/llm_interface.py)
bugs/                one JSON file per bug plus a folder per bug; core-set.txt lists the 10 bugs of the experiment
tests/               20 unit tests (no Docker or API needed) and test fixtures
experiments/         experiment, example and ZIP-building scripts
examples/            one real run traced file by file (see examples/README.md)
results/             raw results of the experiment (150 runs) and the analysis output
feedback/            Feedback_Resolution_Table.pdf (how we answered the A1 and A2 comments)
REPRODUCIBILITY.md   versions, setup, how to run everything, time and cost
```

## How to run

Run everything from the repo root. On Ubuntu/WSL, activate the venv first (`source .venv/bin/activate`).

Run `setup.bat` once, then use these scripts (full instructions, versions and troubleshooting are in `REPRODUCIBILITY.md`):

| Script | What it does | Time / cost |
|--------|--------------|-------------|
| `setup.bat` | one-time setup (venv, packages, `.env`) | 1 to 2 min |
| `run_all.bat` | checks, unit tests, sample run, demo and analysis, with OK or FAILED per stage | 10 to 15 min, under 0.05 USD |
| `run.bat` | 3 trials of C1 on requests-3179 (extra arguments are passed through, e.g. `run.bat --trials 1`) | 3 to 5 min |
| `run_experiment_demo.bat` | requests-3179, C0 to C4, 1 trial each | 5 to 8 min |
| `run_experiment.bat` | the full experiment: 10 bugs x 5 conditions x 3 trials = 150 runs | about 2.6 h, about 0.10 USD |
| `run_analysis.bat` | statistics and tables of the final report, from the shipped raw results | under 1 min |

Direct command behind `run.bat` (works on Ubuntu too): `python -m src.run --bug requests-3179 --condition C1 --trials 3`

Results go to `results/<run id>/` (one folder per step, plus `run.log`) and `results/<run id>.jsonl`. `results/` is gitignored in the repo; the ZIP ships the 150 runs of the reported experiment (ID `20261126T212103Z`). Add `--fake-llm FILE` to test the loop without calling the API.

### Checks

```
python -m unittest discover -s tests
```

Runs the 20 unit tests (no Docker or API needed). Expected: `Ran 20 tests ... OK`.

```
python -m src.validator
```

Runs requests-3179 on the buggy and the fixed file, checks the bug, and writes `bugs/requests-3179/baseline.json` (the original errors and the tests that pass with the fix).

```
python -m src.classifier
```

Runs requests-3179 on the developer fix, the buggy code and the saved C1 answer, and prints the result for each (expected: PASS, SAME_FAILURE, PASS).

```
python -m src.clue_static requests-3179
```

Runs mypy on the buggy function of requests-3179 and prints the static clue.

```
python -m src.clue_runtime requests-3179
```

Runs the failing test of requests-3179 in the container and prints the runtime clue.

## API key

The DeepSeek API key goes in a local `.env` file, which `.gitignore` already excludes. Never commit the key. After `setup.bat` (or after copying `.env.example` to `.env` yourself), paste the key after `DEEPSEEK_API_KEY=`.

## Conventions

- Line endings: LF everywhere, except `.bat` files, which must be CRLF. `.gitattributes` enforces the `.bat` rule. In VS Code, check the bottom-right corner says LF (CRLF for `.bat`).
- Paths: use `pathlib.Path`, relative to the repo root in config files. No hard-coded `/home/...` or `C:\...`.
- Open files with `encoding="utf-8"`. Run programs as a list with `subprocess.run`, never `shell=True`.

## Authors

- Ankit
- Pravesh
# type-aware-apr

Type-aware, LLM-based automated program repair (APR) for Python type errors.

> **Status:** final deliverable (A3) of a course project, November 2026. Headline result: 146 of 150 runs found a plausible patch, 54 of 55 distinct patches were judged correct, and no condition differed significantly from the baseline C1 (the baseline was already at the ceiling). Details: `Final_Report.pdf`. How to reproduce everything: `REPRODUCIBILITY.md`.

## What this project is

Python programs often crash with type errors (for example, adding an `int` to a `str`). This project tests whether giving an LLM **type clues** helps it repair those bugs better than a plain conversational repair loop.

The tool takes a real buggy Python project, runs its failing test, sends the bug to an LLM, applies the suggested patch, reruns the tests, and feeds the result back to the LLM for another try (up to 10 tries per run).

## Type clues

- **Runtime clue:** the actual types and values of local variables when the `TypeError` happens, collected while the failing test runs.
- **Static clue:** warnings from the `mypy` type checker for the buggy function.

## Experimental conditions

| Condition | What the LLM gets |
|-----------|-------------------|
| C0 | Single-shot reference: the same first prompt, up to 10 independent tries, no conversation |
| C1 | Baseline: conversational repair loop, no type clues |
| C2 | C1 + runtime clue |
| C3 | C1 + static clue |
| C4 | C1 + both clues |

Each bug and condition pair is run 3 times.

## Setup

- **Benchmark:** bugs from [PyTER](https://github.com/kupl/PyTER), run inside Docker so each bug gets the old Python version it needs.
- **LLM:** DeepSeek (`deepseek-flash`, thinking disabled). Exact model, pricing and other settings are in `config/model_config.json` and the final report.
- **Bug set:** 10 bugs from the PyTER examples, listed in `bugs/core-set.txt`. `requests-3179` is also the sample bug used by `run.bat` and the checks.
- **Requirements:**
  - Windows: Python 3 for Windows (3.14 on both our machines), Docker Desktop and the `pyter` image. Nothing else (no bash, WSL or Unix tools).
  - Ubuntu/WSL: Python 3 (3.14), Docker and the `pyter` image.
  - About 20 GB of free disk space for the image (it is about 7.5 GB).
- **Install:**
  1. Python packages (currently `openai`, `python-dotenv` and `mypy`):
     - Windows: run `setup.bat` once. It checks python, docker and the `pyter` image, creates `.venv`, installs `requirements.txt` into it, and copies `.env.example` to `.env` if `.env` is missing.
     - Ubuntu/WSL: `python3 -m venv .venv`, then `source .venv/bin/activate`, then `python -m pip install -r requirements.txt`.
     - Always use `python -m pip`, never bare `pip` (a machine can have more than one Python).
  2. The `pyter` image: download the image `.tar` from the figshare link in the [PyTER README](https://github.com/kupl/PyTER), then run `docker import <downloaded-file>.tar pyter`.
  3. Check it worked: `docker images` should list a line starting with `pyter`.

## Layout

```
src/                 pipeline code (a Python package; run modules from the repo root with python -m src.NAME)
prompts/             prompt templates (loaded by src/prompts.py)
config/              model_config.json (model, prices and other LLM settings, read by src/llm_interface.py)
bugs/                one JSON file per bug plus a folder per bug; core-set.txt lists the 10 bugs of the experiment
tests/               20 unit tests (no Docker or API needed) and test fixtures
experiments/         experiment, example and ZIP-building scripts
examples/            one real run traced file by file (see examples/README.md)
results/             raw results of the experiment (150 runs) and the analysis output
feedback/            Feedback_Resolution_Table.pdf (how we answered the A1 and A2 comments)
REPRODUCIBILITY.md   versions, setup, how to run everything, time and cost
```

## How to run

Run everything from the repo root. On Ubuntu/WSL, activate the venv first (`source .venv/bin/activate`).

Run `setup.bat` once, then use these scripts (full instructions, versions and troubleshooting are in `REPRODUCIBILITY.md`):

| Script | What it does | Time / cost |
|--------|--------------|-------------|
| `setup.bat` | one-time setup (venv, packages, `.env`) | 1 to 2 min |
| `run_all.bat` | checks, unit tests, sample run, demo and analysis, with OK or FAILED per stage | 10 to 15 min, under 0.05 USD |
| `run.bat` | 3 trials of C1 on requests-3179 (extra arguments are passed through, e.g. `run.bat --trials 1`) | 3 to 5 min |
| `run_experiment_demo.bat` | requests-3179, C0 to C4, 1 trial each | 5 to 8 min |
| `run_experiment.bat` | the full experiment: 10 bugs x 5 conditions x 3 trials = 150 runs | about 2.6 h, about 0.10 USD |
| `run_analysis.bat` | statistics and tables of the final report, from the shipped raw results | under 1 min |

Direct command behind `run.bat` (works on Ubuntu too): `python -m src.run --bug requests-3179 --condition C1 --trials 3`

Results go to `results/<run id>/` (one folder per step, plus `run.log`) and `results/<run id>.jsonl`. `results/` is gitignored in the repo; the ZIP ships the 150 runs of the reported experiment (ID `20261126T212103Z`). Add `--fake-llm FILE` to test the loop without calling the API.

### Checks

```
python -m unittest discover -s tests
```

Runs the 20 unit tests (no Docker or API needed). Expected: `Ran 20 tests ... OK`.

```
python -m src.validator
```

Runs requests-3179 on the buggy and the fixed file, checks the bug, and writes `bugs/requests-3179/baseline.json` (the original errors and the tests that pass with the fix).

```
python -m src.classifier
```

Runs requests-3179 on the developer fix, the buggy code and the saved C1 answer, and prints the result for each (expected: PASS, SAME_FAILURE, PASS).

```
python -m src.clue_static requests-3179
```

Runs mypy on the buggy function of requests-3179 and prints the static clue.

```
python -m src.clue_runtime requests-3179
```

Runs the failing test of requests-3179 in the container and prints the runtime clue.

## API key

The DeepSeek API key goes in a local `.env` file, which `.gitignore` already excludes. Never commit the key. After `setup.bat` (or after copying `.env.example` to `.env` yourself), paste the key after `DEEPSEEK_API_KEY=`.

## Conventions

- Line endings: LF everywhere, except `.bat` files, which must be CRLF. `.gitattributes` enforces the `.bat` rule. In VS Code, check the bottom-right corner says LF (CRLF for `.bat`).
- Paths: use `pathlib.Path`, relative to the repo root in config files. No hard-coded `/home/...` or `C:\...`.
- Open files with `encoding="utf-8"`. Run programs as a list with `subprocess.run`, never `shell=True`.

## Authors

- Ankit (ankitKh-stack)
- Pravesh (pravesh500)
