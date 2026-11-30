"""Stage 7 analysis (stdlib only).
python analyze.py --results <results dir> --experiment 20261126T212103Z [--key review_key.csv --labels consensus.csv] [--bugs-n 10]
consensus.csv columns: id,label (label correct / not_correct).  Without --key/--labels only plausible-fix results are produced.
Unit of analysis = bug. Per bug and condition: fixed = plausible in >=1 of 3 trials. Calls = mean over trials of calls to first
plausible (unsolved trial = --unsolved, default 11, decided by Ankit 2026-11-28). Tokens = mean over trials of input+output tokens."""
import argparse, csv, json, itertools, statistics as st
from math import comb
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument("--results", required=True); ap.add_argument("--experiment", required=True)
ap.add_argument("--key"); ap.add_argument("--labels"); ap.add_argument("--reviewers", nargs=2, metavar="LABELS_CSV")
ap.add_argument("--unsolved", type=int, default=11)
a = ap.parse_args()
R = Path(a.results); exp = R / "experiments" / a.experiment
plan = json.loads((exp / "plan.json").read_text())
bugs, conds = plan["bugs"], plan["conditions"]
prog = {}
for l in (exp / "progress.jsonl").read_text().splitlines():
    if l.strip():
        r = json.loads(l); prog[(r["bug"], r["condition"], r["trial"])] = r
U = {}; CAT = {}
for k, r in prog.items():
    run = None; ti = to = 0; t = 0.0
    for l in (R / f"{r['run_id']}.jsonl").read_text().splitlines():
        d = json.loads(l)
        if d.get("type") == "run": run = d
        if d.get("type") == "attempt":
            t += d.get("latency_s", 0) + d.get("test_seconds", 0)
            CAT.setdefault(k[1], {}); CAT[k[1]][d["category"]] = CAT[k[1]].get(d["category"], 0) + 1
    U[k] = dict(plaus=r["outcome"] == "plausible", used=r["calls_used"], calls=r["calls_used"] if r["outcome"] == "plausible" else a.unsolved,
                tok=run["total_input_tokens"] + run["total_output_tokens"], cost=r["cost_usd"], time=t, run_id=r["run_id"])
correct = None
if a.key and a.labels:
    lab = {r["id"]: r["label"] for r in csv.DictReader(open(a.labels))}
    keymap = {(r["run_id"], int(r["trial"])): r["id"] for r in csv.DictReader(open(a.key))}
    for k, u in U.items():
        u["correct"] = u["plaus"] and lab.get(keymap.get((u["run_id"], k[2])), "") == "correct"
    correct = True
 
def holm(p):
    o = sorted(range(len(p)), key=lambda i: p[i]); out = [0] * len(p); m = 0
    for r, i in enumerate(o):
        m = max(m, min(1, (len(p) - r) * p[i])); out[i] = m
    return out
def mcnemar(x, y):
    b = sum(1 for i, j in zip(x, y) if i and not j); c = sum(1 for i, j in zip(x, y) if j and not i); n = b + c
    if n == 0: return b, c, 1.0
    return b, c, min(1.0, 2 * sum(comb(n, k) for k in range(0, min(b, c) + 1)) / 2 ** n)
def wilcoxon(x, y):
    d = [round(i - j, 9) for i, j in zip(x, y) if abs(i - j) > 1e-12]; n = len(d)  # round so equal differences tie
    if n == 0: return 0, 1.0
    s = sorted(abs(v) for v in d); rk = {}
    for v in set(s):
        idx = [i + 1 for i, w in enumerate(s) if w == v]; rk[v] = sum(idx) / len(idx)
    r = [rk[abs(v)] for v in d]; obs = sum(rk_ for rk_, v in zip(r, d) if v > 0); tot = sum(r)
    stat = min(obs, tot - obs); cnt = 0
    for sg in itertools.product((0, 1), repeat=n):
        w = sum(rr for rr, s_ in zip(r, sg) if s_); cnt += min(w, tot - w) <= stat + 1e-9
    return stat, cnt / 2 ** n
def effect(x, y):
    """Matched-pairs rank-biserial r and median paired difference (x - y)."""
    d = [round(i - j, 9) for i, j in zip(x, y)]; nz = [v for v in d if abs(v) > 1e-12]
    if not nz: return 0.0, 0.0
    s = sorted(abs(v) for v in nz); rk = {v: sum(i + 1 for i, w in enumerate(s) if w == v) / s.count(v) for v in set(s)}
    wp = sum(rk[abs(v)] for v in nz if v > 0); wm = sum(rk[abs(v)] for v in nz if v < 0)
    return (wp - wm) / (wp + wm), st.median(d)
def sd(v): return st.stdev(v) if len(v) > 1 else 0.0
def fixed(c, flag): return [any(U[(b, c, t)][flag] for t in (1, 2, 3)) for b in bugs]
def mean(c, f): return [st.mean(U[(b, c, t)][f] for t in (1, 2, 3)) for b in bugs]
 
o = []; p = o.append
p(f"# Stage 7 analysis, experiment {a.experiment}\n\nUnit of analysis: bug (n={len(bugs)}). Fixed = at least 1 of 3 trials.\n")
flags = [("plaus", "plausible")] + ([("correct", "correct")] if correct else [])
p("## Table 1: bugs fixed and unit-level rate\n\n| Condition | " + " | ".join(f"Bugs {n} (of {len(bugs)}) | Runs {n} (of {3*len(bugs)})" for _, n in flags) + " |\n|---|" + "---|---|" * len(flags))
for c in conds:
    p(f"| {c} | " + " | ".join(f"{sum(fixed(c,f))} | {sum(U[(b,c,t)][f] for b in bugs for t in (1,2,3))}" for f, _ in flags) + " |")
p(f"\n## Table 2: effort (means over runs; median per bug for calls)\n\n| Condition | Median calls/bug (3-trial mean, unsolved={a.unsolved}) | Mean tokens/run | Mean cost USD/run | Median time s/run |\n|---|---|---|---|---|")
for c in conds:
    rs = [U[(b, c, t)] for b in bugs for t in (1, 2, 3)]
    p(f"| {c} | {st.median(mean(c,'calls')):.2f} | {st.mean(r['tok'] for r in rs):.0f} | {st.mean(r['cost'] for r in rs):.6f} | {st.median(r['time'] for r in rs):.1f} |")
p("\n## Per-bug plausible trials (of 3)\n\n| Bug | " + " | ".join(conds) + " |\n|---|" + "---|" * len(conds))
for b in bugs: p(f"| {b} | " + " | ".join(str(sum(U[(b,c,t)]['plaus'] for t in (1,2,3))) for c in conds) + " |")
p("\n## Exact McNemar (bugs fixed), Holm over C2/C3/C4 vs C1; C0 vs C1 separate\n\n| Outcome | Contrast | only-A | only-C1 | p | p Holm |\n|---|---|---|---|---|---|")
for f, n in flags:
    res = [(c,) + mcnemar(fixed(c, f), fixed("C1", f)) for c in ("C2", "C3", "C4")]
    h = holm([r[3] for r in res])
    for r, hp in zip(res, h): p(f"| {n} | {r[0]} vs C1 | {r[1]} | {r[2]} | {r[3]:.4f} | {hp:.4f} |")
    r = mcnemar(fixed("C0", f), fixed("C1", f)); p(f"| {n} | C0 vs C1 | {r[0]} | {r[1]} | {r[2]:.4f} | n/a |")
for fld, title in (("calls", f"calls to first plausible (3-trial mean, unsolved={a.unsolved})"), ("tok", "total tokens (3-trial mean)")):
    p(f"\n## Exact Wilcoxon signed-rank on {title}, Holm over C2/C3/C4 vs C1\n\n| Contrast | n nonzero pairs | W | p | p Holm |\n|---|---|---|---|---|")
    res = []
    for c in ("C2", "C3", "C4"):
        x, y = mean(c, fld), mean("C1", fld); res.append((c, sum(abs(i - j) > 1e-12 for i, j in zip(x, y)), *wilcoxon(x, y)))
    for r, hp in zip(res, holm([r[3] for r in res])): p(f"| {r[0]} vs C1 | {r[1]} | {r[2]:.1f} | {r[3]:.4f} | {hp:.4f} |")
    p("\nEffect size (matched-pairs rank-biserial r, negative = less than C1) and median paired difference:\n")
    for c in ("C2", "C3", "C4", "C0"):
        r_, md = effect(mean(c, fld), mean("C1", fld)); p(f"- {c} vs C1: r = {r_:.2f}, median difference = {md:.2f}")
sb = [b for b in bugs if b in ("requests-3368", "requests-3390")]
p("\n## C3 vs C1 on the 2 bugs with a static clue (descriptive)\n\n| Bug | C1 plausible/3 | C3 plausible/3 | C1 mean calls | C3 mean calls |\n|---|---|---|---|---|")
for b in sb: p(f"| {b} | {sum(U[(b,'C1',t)]['plaus'] for t in (1,2,3))} | {sum(U[(b,'C3',t)]['plaus'] for t in (1,2,3))} | {st.mean(U[(b,'C1',t)]['calls'] for t in (1,2,3)):.2f} | {st.mean(U[(b,'C3',t)]['calls'] for t in (1,2,3)):.2f} |")
p("\n## Table 2b: spread per run (30 runs per condition)\n\n| Condition | Tokens mean (SD) | Tokens median | Cost USD mean (SD) | Cost median | Time s mean (SD) | Time median |\n|---|---|---|---|---|---|---|")
for c in conds:
    rs = [U[(b, c, t)] for b in bugs for t in (1, 2, 3)]; f = lambda k: [r[k] for r in rs]
    p(f"| {c} | {st.mean(f('tok')):.0f} ({sd(f('tok')):.0f}) | {st.median(f('tok')):.0f} | {st.mean(f('cost')):.6f} ({sd(f('cost')):.6f}) | {st.median(f('cost')):.6f} | {st.mean(f('time')):.1f} ({sd(f('time')):.1f}) | {st.median(f('time')):.1f} |")
order = ["PASS", "SAME_FAILURE", "NEW_FAILURE", "TIMEOUT", "INVALID_OUTPUT", "SYNTAX_ERROR", "SIGNATURE_VIOLATION", "INFRA_ERROR"]
p("\n## Table 2c: outcome of every LLM call\n\n| Condition | Calls | " + " | ".join(order) + " |\n|---|---|" + "---|" * len(order))
tot = {o: 0 for o in order}
for c in conds:
    cc = CAT.get(c, {}); [tot.__setitem__(o, tot[o] + cc.get(o, 0)) for o in order]
    p(f"| {c} | {sum(cc.values())} | " + " | ".join(str(cc.get(o, 0)) for o in order) + " |")
p(f"| Total | {sum(tot.values())} | " + " | ".join(str(tot[o]) for o in order) + " |")
p("\n## Table 3: calls among plausible runs only (no imputation), and runs solved on call 1\n\n| Condition | Plausible runs | Mean (SD) | Median | Max | Solved on call 1 (of 30) |\n|---|---|---|---|---|---|")
for c in conds:
    v = [U[(b, c, t)]["used"] for b in bugs for t in (1, 2, 3) if U[(b, c, t)]["plaus"]]
    p(f"| {c} | {len(v)} | {st.mean(v):.2f} ({sd(v):.2f}) | {st.median(v):g} | {max(v)} | {sum(x == 1 for x in v)} |")
p("\n## Cumulative fix curve: runs plausible by counted call k (of 30)\n\n| Condition | " + " | ".join(f"k={k}" for k in range(1, 11)) + " |\n|---|" + "---|" * 10)
for c in conds:
    v = [U[(b, c, t)]["used"] for b in bugs for t in (1, 2, 3) if U[(b, c, t)]["plaus"]]
    p(f"| {c} | " + " | ".join(str(sum(x <= k for x in v)) for k in range(1, 11)) + " |")
if a.reviewers:
    A, B = ({r["id"]: r["label"] for r in csv.DictReader(open(f, encoding="utf-8"))} for f in a.reviewers)
    ids = sorted(set(A) & set(B)); agree = sum(A[i] == B[i] for i in ids); n = len(ids)
    cats = sorted(set(A.values()) | set(B.values())); po = agree / n
    pe = sum((sum(A[i] == c for i in ids) / n) * (sum(B[i] == c for i in ids) / n) for c in cats)
    kappa = 1.0 if pe == 1 else (po - pe) / (1 - pe)
    p(f"\n## Reviewer agreement\n\n{n} patches, raw agreement {agree}/{n} = {100*po:.1f}%, Cohen's kappa = {kappa:.2f}. Labels per reviewer: " + "; ".join(f"{c}: {sum(A[i]==c for i in ids)} / {sum(B[i]==c for i in ids)}" for c in cats))
p("\nLimitations: static clue empty on 8/10 bugs (C3 first prompt = C1, C4 = C2 there); most bugs solved on call 1 (ceiling), so few discordant pairs; n=10 bugs.")
print("\n".join(o))
 