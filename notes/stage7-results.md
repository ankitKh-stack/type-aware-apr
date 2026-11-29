# Stage 7 analysis, experiment 20261126T212103Z

Unit of analysis: bug (n=10). Fixed = at least 1 of 3 trials.

## Table 1: bugs fixed and unit-level rate

| Condition | Bugs plausible (of 10) | Runs plausible (of 30) | Bugs correct (of 10) | Runs correct (of 30) |
|---|---|---|---|---|
| C0 | 10 | 30 | 10 | 30 |
| C1 | 10 | 29 | 10 | 29 |
| C2 | 10 | 29 | 10 | 29 |
| C3 | 10 | 28 | 10 | 27 |
| C4 | 10 | 30 | 10 | 30 |

## Table 2: effort (means over runs; median per bug for calls)

| Condition | Median calls/bug (3-trial mean, unsolved=11) | Mean tokens/run | Mean cost USD/run | Median time s/run |
|---|---|---|---|---|
| C0 | 1.17 | 2017 | 0.000807 | 10.5 |
| C1 | 1.67 | 3067 | 0.000860 | 9.0 |
| C2 | 1.00 | 1760 | 0.000449 | 7.6 |
| C3 | 1.33 | 2825 | 0.000782 | 8.9 |
| C4 | 1.17 | 1490 | 0.000394 | 8.0 |

## Per-bug plausible trials (of 3)

| Bug | C0 | C1 | C2 | C3 | C4 |
|---|---|---|---|---|---|
| requests-3368 | 3 | 3 | 3 | 3 | 3 |
| luigi-25 | 3 | 2 | 3 | 1 | 3 |
| luigi-3 | 3 | 3 | 3 | 3 | 3 |
| requests-3390 | 3 | 3 | 2 | 3 | 3 |
| requests-3179 | 3 | 3 | 3 | 3 | 3 |
| luigi-14 | 3 | 3 | 3 | 3 | 3 |
| luigi-22 | 3 | 3 | 3 | 3 | 3 |
| luigi-4 | 3 | 3 | 3 | 3 | 3 |
| luigi-26 | 3 | 3 | 3 | 3 | 3 |
| requests-4723 | 3 | 3 | 3 | 3 | 3 |

## Exact McNemar (bugs fixed), Holm over C2/C3/C4 vs C1; C0 vs C1 separate

| Outcome | Contrast | only-A | only-C1 | p | p Holm |
|---|---|---|---|---|---|
| plausible | C2 vs C1 | 0 | 0 | 1.0000 | 1.0000 |
| plausible | C3 vs C1 | 0 | 0 | 1.0000 | 1.0000 |
| plausible | C4 vs C1 | 0 | 0 | 1.0000 | 1.0000 |
| plausible | C0 vs C1 | 0 | 0 | 1.0000 | n/a |
| correct | C2 vs C1 | 0 | 0 | 1.0000 | 1.0000 |
| correct | C3 vs C1 | 0 | 0 | 1.0000 | 1.0000 |
| correct | C4 vs C1 | 0 | 0 | 1.0000 | 1.0000 |
| correct | C0 vs C1 | 0 | 0 | 1.0000 | n/a |

## Exact Wilcoxon signed-rank on calls to first plausible (3-trial mean, unsolved=11), Holm over C2/C3/C4 vs C1

| Contrast | n nonzero pairs | W | p | p Holm |
|---|---|---|---|---|
| C2 vs C1 | 6 | 5.0 | 0.2812 | 0.5625 |
| C3 vs C1 | 8 | 12.0 | 0.4141 | 0.5625 |
| C4 vs C1 | 7 | 1.5 | 0.0469 | 0.1406 |

## Exact Wilcoxon signed-rank on total tokens (3-trial mean), Holm over C2/C3/C4 vs C1

| Contrast | n nonzero pairs | W | p | p Holm |
|---|---|---|---|---|
| C2 vs C1 | 10 | 15.0 | 0.2324 | 0.5801 |
| C3 vs C1 | 10 | 14.0 | 0.1934 | 0.5801 |
| C4 vs C1 | 10 | 14.0 | 0.1934 | 0.5801 |

## C3 vs C1 on the 2 bugs with a static clue (descriptive)

| Bug | C1 plausible/3 | C3 plausible/3 | C1 mean calls | C3 mean calls |
|---|---|---|---|---|
| requests-3368 | 3 | 3 | 1.67 | 1.00 |
| requests-3390 | 3 | 3 | 3.33 | 3.00 |

Limitations: static clue empty on 8/10 bugs (C3 first prompt = C1, C4 = C2 there); most bugs solved on call 1 (ceiling), so few discordant pairs; n=10 bugs.
