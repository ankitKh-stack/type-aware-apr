"""Copy one real run into examples/ under the file names A3 asks for.

Usage (repo root):  python -m experiments.make_examples RUN_ID [--results results]
Needs results/<RUN_ID>.jsonl; uses results/<RUN_ID>/ (per-call trace folder) when present.
Nothing is sent to the LLM; this only copies and reformats logged data.
"""
import argparse, difflib, json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EX = ROOT / "examples"


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def dump(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_id"); ap.add_argument("--results", default=str(ROOT / "results"))
    a = ap.parse_args()
    R = Path(a.results)
    records = [json.loads(l) for l in (R / f"{a.run_id}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    attempts = [r for r in records if r["type"] == "attempt"]
    run = [r for r in records if r["type"] == "run"][-1]
    trial = run["trial"]
    bug = json.loads((ROOT / "bugs" / f"{run['bug_id']}.json").read_text(encoding="utf-8"))
    folder = R / a.run_id
    have_folder = folder.is_dir()

    for sub in ("input", "prompts", "llm_responses", "intermediate", "logs", "output"):
        d = EX / sub
        if d.exists(): shutil.rmtree(d)
        d.mkdir(parents=True)

    # 1. input
    write(EX / "input" / "sample_input.json", dump({"bug": bug, "condition": run["condition"], "trial": trial,
                                                     "settings": {"max_calls": 10, "exchanges_per_conversation": 3, "pass_reruns": 3}}))
    shutil.copy(ROOT / bug["buggy_file"], EX / "input" / Path(bug["buggy_file"]).name)

    # 2. preprocessing output (per run)
    for name in ("01_failure_record.json", "01_clues.json"):
        if have_folder and (folder / name).exists():
            shutil.copy(folder / name, EX / "intermediate" / name)
    if not (EX / "intermediate" / "01_clues.json").exists():
        write(EX / "intermediate" / "01_clues.json", dump(attempts[0]["clues"]))

    # 3. per call: prompt, raw response, parsed function, classification, feedback
    from src.ast_tools import parse_source, find_function
    from src.response_parser import parse_response
    from src.patch_applier import apply_patch
    source = (ROOT / bug["buggy_file"]).read_text(encoding="utf-8")
    original = find_function(parse_source(source), bug["target_class"], bug["target_function"])
    final_patched = None
    for at in attempts:
        n = at["call"]; tag = "" if n == 1 else f"_call{n}"
        msgs = at["messages_sent"]
        write(EX / "prompts" / f"sample_prompt{tag}.txt",
              "".join(f"===== {m['role'].upper()} =====\n{m['content']}\n\n" for m in msgs))
        write(EX / "intermediate" / f"call{n}_A_prompt_builder_to_llm_interface.json",
              dump({"run_id": at["run_id"], "bug_id": at["bug_id"], "condition": at["condition"], "trial": at["trial"],
                    "call": n, "model": at["model"], "temperature": at["temperature"], "max_tokens": at["max_tokens"],
                    "clues_sent": at["clues"], "messages": msgs}))
        write(EX / "llm_responses" / f"sample_llm_response{tag}.txt", at["response"] or "")
        write(EX / "intermediate" / f"call{n}_B_llm_interface_to_response_parser.json",
              dump({k: at[k] for k in ("timestamp", "model", "input_cache_hit_tokens", "input_cache_miss_tokens",
                                       "output_tokens", "latency_s", "cost_usd", "api_retries")} | {"response": at["response"]}))
        parsed = parse_response(at["response"], original) if at["response"] else None
        if parsed and parsed["function_source"]:
            write(EX / "intermediate" / f"call{n}_C_response_parser_to_patch_applier.py", parsed["function_source"] + "\n")
            patched = apply_patch(source, bug["target_class"], bug["target_function"], parsed["function_source"])
            if at["category"] == "PASS": final_patched = patched
        write(EX / "intermediate" / f"call{n}_D_classifier_result.json",
              dump({"category": at["category"], "reason": at["reason"], "new_failure": at["new_failure"],
                    "pass_reruns": at["reruns"], "test_seconds": at["test_seconds"], "counts_as_try": at["counts_as_try"]}))
        if have_folder:
            cd = folder / f"trial_{trial}" / f"call_{n}"
            for name in ("07_junit.xml", "07_test_output.txt", "09_feedback.txt", "06_patched_file.py"):
                if (cd / name).exists():
                    shutil.copy(cd / name, EX / "intermediate" / f"call{n}_{name}")

    # 4. logs
    shutil.copy(R / f"{a.run_id}.jsonl", EX / "logs" / "sample_run.jsonl")
    if have_folder and (folder / "run.log").exists():
        shutil.copy(folder / "run.log", EX / "logs" / "sample_run.log")
    else:
        lines = [f"{at['timestamp']}  trial {trial} call {at['call']}  llm_call ok, {at['output_tokens']} output tokens, "
                 f"{at['cost_usd']:.6f} USD -> {at['category']}" + (f" reruns={at['reruns']}" if at["reruns"] else "")
                 for at in attempts]
        lines.append(f"run {run['run_id']}: {run['outcome']} after {run['calls_used']} call(s), cost {run['total_cost_usd']:.6f} USD")
        write(EX / "logs" / "sample_run.log", "# Rebuilt from sample_run.jsonl (the run folder was not available).\n" + "\n".join(lines) + "\n")

    # 5. output
    write(EX / "output" / "sample_output.json", dump(run))
    if final_patched:
        diff = difflib.unified_diff(source.splitlines(True), final_patched.splitlines(True),
                                    f"a/{bug['target_file']}", f"b/{bug['target_file']}")
        write(EX / "output" / "repair.patch", "".join(diff))
    print(f"examples/ rebuilt from run {a.run_id} ({run['bug_id']}, {run['condition']}, trial {trial}); "
          f"run folder {'used' if have_folder else 'not found, JSONL only'}")


if __name__ == "__main__":
    main()
