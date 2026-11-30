"""Build the A3 submission ZIP from this repository.

Usage (from the repo root):
    python -m experiments.build_a3_zip --report PATH\\TO\\Final_Report.pdf --feedback PATH\\TO\\Feedback_Resolution_Table.pdf

The ZIP holds the files and folders listed in A3 section 9 at its top level, plus bugs/ (bug
records the scripts need). It ships only the raw results of the reported experiment, never .env,
.venv or caches, and stops if a required file is missing.
"""
import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "Deliverable#3_Ankit_Kharel_and_Pravesh_Bhandari.zip"
EXPERIMENT = "20261126T212103Z"

TOP_FILES = [
    "README.md", "REPRODUCIBILITY.md", ".env.example", "requirements.txt",
    "setup.bat", "run_all.bat", "run.bat", "run_experiment.bat",
    "run_experiment_demo.bat", "run_analysis.bat",
]
FOLDERS = ["src", "prompts", "config", "tests", "examples", "experiments", "bugs"]
EXAMPLE_SUBS = ["input", "prompts", "llm_responses", "intermediate", "logs", "output"]
SKIP_PARTS = {"__pycache__", ".mypy_cache", ".pytest_cache", ".venv", ".git"}
SKIP_NAMES = {".env", ".DS_Store", "Thumbs.db", ".gitkeep"}


def wanted(path):
    if SKIP_PARTS.intersection(path.parts) or path.name in SKIP_NAMES:
        return False
    return path.is_file() and path.suffix not in (".pyc", ".zip")


def result_files():
    """The reported experiment's folder plus one JSONL per run listed in its progress log."""
    res = ROOT / "results"
    exp = res / "experiments" / EXPERIMENT
    files = [p for p in sorted(exp.rglob("*")) if wanted(p)]
    run_ids = set()
    for line in (exp / "progress.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            run_ids.add(json.loads(line)["run_id"])
    missing = []
    for rid in sorted(run_ids):
        p = res / f"{rid}.jsonl"
        (files if p.exists() else missing).append(p)
    analysis = res / "analysis" / "stage7-results.md"
    if analysis.exists():
        files.append(analysis)
    return files, run_ids, missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", required=True, help="Final_Report.pdf")
    ap.add_argument("--feedback", required=True, help="Feedback_Resolution_Table.pdf")
    ap.add_argument("--out", default=str(ROOT.parent / NAME))
    a = ap.parse_args()

    problems = []
    report, feedback = Path(a.report), Path(a.feedback)
    for p in (report, feedback):
        if not p.is_file():
            problems.append(f"not found: {p}")
    for f in TOP_FILES:
        if not (ROOT / f).is_file():
            problems.append(f"missing top-level file: {f}")
    for sub in EXAMPLE_SUBS:
        d = ROOT / "examples" / sub
        if not d.is_dir() or not any(wanted(p) for p in d.rglob("*")):
            problems.append(f"examples/{sub}/ is empty")
    if not (ROOT / "results" / "experiments" / EXPERIMENT / "progress.jsonl").is_file():
        problems.append(f"results/experiments/{EXPERIMENT}/ is missing (copy the raw results in first)")
    else:
        files, run_ids, missing = result_files()
        if missing:
            problems.append(f"{len(missing)} of {len(run_ids)} run JSONL files missing in results/, e.g. {missing[0].name}")
    if problems:
        print("NOT BUILT:")
        for p in problems:
            print("  -", p)
        sys.exit(1)

    entries = [(report, "Final_Report.pdf"), (feedback, "feedback/Feedback_Resolution_Table.pdf")]
    entries += [(ROOT / f, f) for f in TOP_FILES]
    for folder in FOLDERS:
        for p in sorted((ROOT / folder).rglob("*")):
            if wanted(p) and p.name != "build_a3_zip.py":
                entries.append((p, p.relative_to(ROOT).as_posix()))
    entries += [(p, p.relative_to(ROOT).as_posix()) for p in files]

    out = Path(a.out)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for src, arc in entries:
            z.write(src, arc)
        # keep the empty output folders the scripts write into
        for d in ("results/analysis/", "feedback/"):
            if not any(arc.startswith(d) for _, arc in entries):
                z.writestr(d, "")

    key = re.compile(rb"sk-[A-Za-z0-9]{20,}")
    secrets = [arc for src, arc in entries if key.search(src.read_bytes())]
    size = out.stat().st_size / 1e6
    print(f"Built {out} ({len(entries)} files, {size:.1f} MB, {len(run_ids)} runs of {EXPERIMENT}).")
    if secrets:
        print("WARNING: check these entries for secrets:", secrets)


if __name__ == "__main__":
    main()
