# Reproducibility

This package repairs Python TypeErrors from the PyTER benchmark with a conversational LLM loop
(DeepSeek `deepseek-flash`) and compares five prompt conditions (C0 to C4). Everything below runs
from a plain Windows Command Prompt in the folder that holds this file. No bash, WSL or Unix tools
are needed.

The short version:

```
setup.bat
(open .env and paste your DeepSeek API key after DEEPSEEK_API_KEY=)
run_all.bat
```

## 1. Required software and versions

| Software | Version we used | Notes |
|---|---|---|
| Windows | 10 or 11, 64-bit | Command Prompt only |
| Python for Windows | 3.14 | Tick "Add python.exe to PATH" when installing |
| Docker Desktop for Windows | 4.94.0 (Engine 29.8.2) | Must be running, Linux containers mode |
| PyTER Docker image `pyter` | from the PyTER figshare download | About 7.5 GB; needs about 20 GB free disk |
| Python packages | `requirements.txt`: openai 3.46.0, python-dotenv 1.2.4, mypy 2.4.0 | Installed by `setup.bat` |
| LLM | DeepSeek API, model `deepseek-flash`, thinking disabled | Settings in `config/model_config.json` |

## 2. Bug environments (one-time, before setup)

The ten bugs run inside the PyTER Docker image, which is too large for this ZIP.

1. Download the image `.tar` from the figshare link in the PyTER README (https://github.com/kupl/PyTER).
2. Import it under the name `pyter`:
   ```
   docker import <downloaded-file>.tar pyter
   ```
3. Check: `docker images` lists a line starting with `pyter`.

The buggy and fixed source files, test commands and baselines for each bug are already in `bugs/`
(one `bugs/<bug-id>.json` plus a `bugs/<bug-id>/` folder). The ten bugs used in the experiment are
listed in `bugs/core-set.txt`.

## 3. Setup and dependency installation

```
setup.bat
```

`setup.bat` checks that `python`, `docker` and the `pyter` image are available (and stops with a
message if not), creates the virtual environment `.venv`, installs `requirements.txt` into it,
copies `.env.example` to `.env`, and creates the `results\` and `examples\` folders.

## 4. API-key configuration

Open `.env` in any text editor and paste your DeepSeek key after the equals sign:

```
DEEPSEEK_API_KEY=sk-...
```

No source file needs editing. The key is never written to logs or results.

## 5. Running everything: `run_all.bat`

```
run_all.bat
```

It runs these stages in order and prints OK or FAILED for each, then a summary with the output
locations. It exits with code 1 if any stage failed.

| Stage | What it does | Time | API cost |
|---|---|---|---|
| 0/4 | Checks `.venv`, `.env` (key present), Docker running, `pyter` image | seconds | none |
| 1/4 | Unit tests: `python -m unittest discover -s tests` (20 tests, no Docker or API) | under 5 s | none |
| 2/4 | `run.bat`: end-to-end sample, 3 trials of C1 on `requests-3179` | about 3 to 5 min | under 0.01 USD |
| 3/4 | `run_experiment_demo.bat`: `requests-3179`, conditions C0 to C4, 1 trial each | about 5 to 8 min | under 0.01 USD |
| 4/4 | `run_analysis.bat`: statistics and tables of the final report from the shipped raw results | under 1 min | none |

Total: about 10 to 15 minutes and well under 0.05 USD. Times depend mostly on Docker: every test
run starts a fresh container.

## 6. Running the system on a sample input: `run.bat`

```
run.bat                 (3 trials of condition C1 on requests-3179)
run.bat --trials 1      (extra arguments are passed to src.run)
.venv\Scripts\python.exe -m src.run --bug requests-3368 --condition C4 --trials 1
```

The input is a bug id: the program reads `bugs/<bug-id>.json` (buggy file, failing test, test
command) and `bugs/<bug-id>/` (the buggy source file). `--condition` picks the prompt: C0 single
shot, C1 conversational baseline, C2 plus runtime type clue, C3 plus mypy clue, C4 plus both.

Output for each trial:

- `results\<run-id>.jsonl`: one record per LLM call and one final run record (outcome, calls,
  tokens, cost).
- `results\<run-id>\`: the full trace of that trial: `run.log`, the clues, every prompt and raw
  LLM response, the parsed patch, the patched file, the JUnit XML and the classifier result.

The run id is the UTC start time, for example `20261126T213520Z`, and is printed on screen.

## 7. Running the experiment

```
run_experiment.bat          (full experiment: 10 bugs x 5 conditions x 3 trials = 150 runs)
run_experiment_demo.bat     (small demo: requests-3179, C0 to C4, 1 trial = 5 runs)
```

Both read `config/experiment_config.json` (bug list, seed, trials, conditions, budget) and stop
cleanly if the budget in that file would be exceeded. Output goes to
`results\experiments\<experiment-id>\` (`plan.json`, `progress.jsonl`, `summary.json`,
`finished.json`), plus the per-run files described in section 6. A stopped experiment can be
resumed with `run_experiment.bat --resume <experiment-id>`.

Our full run (experiment `20261126T212103Z`) took 2.64 hours and cost 0.0988 USD (277 LLM calls).
Expect a similar time and cost. Because the model samples at temperature 1.0, a rerun gives
different individual patches but should give similar totals.

## 8. Running the statistical analysis

```
run_analysis.bat
```

It runs `src/analyze.py` on the raw results of our full experiment, shipped in
`results\experiments\20261126T212103Z\` and `results\<run-id>.jsonl`, together with the manual
review files in `experiments\stage6\`. It writes `results\analysis\stage7-results.md`, which holds
every table and test in the final report:

- plausible and correct runs per condition, with Wilson intervals
- exact McNemar tests against C1, with Holm correction and Newcombe intervals
- exact Wilcoxon tests on calls and on tokens (an unsolved run counts as 11 calls), with Holm
  correction and rank-biserial effect sizes
- tokens, cost and time per condition (Table 2b) and LLM call outcomes (Table 2c)
- calls among plausible runs only, and the cumulative fix curve
- reviewer agreement (raw agreement and Cohen's kappa)

It then prints a short summary of the latest experiment folder. To analyse a new experiment, edit
the `EXP=` line at the top of `run_analysis.bat`.

## 9. Where outputs are generated

| Output | Location |
|---|---|
| One trial: records | `results\<run-id>.jsonl` |
| One trial: full trace and `run.log` | `results\<run-id>\` |
| One experiment | `results\experiments\<experiment-id>\` |
| Analysis tables and tests | `results\analysis\stage7-results.md` |
| Worked example of one run, file by file | `examples\` (see `examples\README.md`) |

## 10. Worked example (`examples/`)

`examples\` holds every file of one real trial: requests-3390, condition C4, trial 1, run
`20261126T213520Z` from the full experiment. It was solved on the second LLM call.
`examples\README.md` walks through it in pipeline order. To rebuild the folder from any run:

```
.venv\Scripts\python.exe -m experiments.make_examples <run-id>
```

## 11. Approximate time and cost

| Workflow | Time | DeepSeek cost |
|---|---|---|
| `setup.bat` (image already imported) | 1 to 2 min | none |
| `run_all.bat` | 10 to 15 min | under 0.05 USD |
| `run_experiment.bat` (full) | about 2.6 h | about 0.10 USD |
| `run_analysis.bat` | under 1 min | none |

## 12. Troubleshooting

- `ERROR: the pyter Docker image is missing`: start Docker Desktop, then repeat section 2.
- `DEEPSEEK_API_KEY in .env is empty`: open `.env` and paste the key with no spaces or quotes.
- A run ends with `INFRA_ERROR`: Docker or the network failed for that call. It is logged and not
  counted as a repair attempt. Rerun the script.
