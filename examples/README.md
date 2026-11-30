# Worked example: one real repair run, file by file

All files here come from one real trial of the full experiment:

- run `20261126T213520Z`, bug `requests-3390`, condition C4 (runtime clue plus mypy clue), trial 1
- outcome: plausible patch on LLM call 2 (call 1 failed the same test), 1,654 tokens, 0.00044 USD

They were extracted with `python -m experiments.make_examples 20261126T213520Z`. The same command
rebuilds this folder from any other run id in `results\`.

## The trace, in pipeline order

```
input/sample_input.json + input/utils_buggy.py          what enters the system
        |  failure_info + clue extractors (Docker)
        v
intermediate/01_clues.json                              runtime clue and mypy clue
        |  prompt builder (src/prompts.py)
        v
prompts/sample_prompt.txt                               the exact text sent to the LLM
intermediate/call1_A_prompt_builder_to_llm_interface.json
        |  LLM interface (src/llm_interface.py) -> DeepSeek API
        v
llm_responses/sample_llm_response.txt                   raw model answer, unchanged
intermediate/call1_B_llm_interface_to_response_parser.json   answer + tokens, latency, cost
        |  response parser (src/response_parser.py): take the code block, check syntax and signature
        v
intermediate/call1_C_response_parser_to_patch_applier.py     the function only, Markdown and prose removed
        |  patch applier + test runner (Docker) + classifier
        v
intermediate/call1_D_classifier_result.json             SAME_FAILURE -> feedback prompt for call 2
        |
prompts/sample_prompt_call2.txt  ->  llm_responses/sample_llm_response_call2.txt
intermediate/call2_A ... call2_D                         call 2: PASS, confirmed by 3 reruns
        |
        v
output/repair.patch                                     final patch (unified diff against the buggy file)
output/sample_output.json                               final run record: outcome, calls, tokens, cost
logs/sample_run.jsonl, logs/sample_run.log              what the run logged
```

## What each folder shows

| Folder | Content |
|---|---|
| `input/` | `sample_input.json`: the bug record the program loads (`bugs/requests-3390.json`: target file and function, test command, bug-exposing tests). `utils_buggy.py`: the buggy source file. |
| `prompts/` | The fully instantiated prompts of call 1 and call 2 (system prompt, buggy function, failing test, error, clues; call 2 adds the feedback on call 1). |
| `llm_responses/` | The raw answers, exactly as the API returned them, with prose and a Markdown code block. |
| `intermediate/` | The data passed between components. `A` = prompt builder to LLM interface (model settings, messages). `B` = LLM interface to response parser (raw answer, tokens, latency, cost, retries). `C` = parser to patch applier (the extracted function after validation). `D` = classifier result (category, test time, the 3 confirming reruns on PASS). |
| `logs/` | `sample_run.jsonl`: the machine-readable log, one record per call plus a final run record. `sample_run.log`: the readable log. |
| `output/` | `repair.patch` and `sample_output.json`. |

Before and after parsing: compare `llm_responses/sample_llm_response.txt` (prose plus a fenced code
block) with `intermediate/call1_C_response_parser_to_patch_applier.py` (only the function, which
is what replaces the buggy function in the file).

## Reproducing it

```
.venv\Scripts\python.exe -m src.run --bug requests-3390 --condition C4 --trials 1
```

The model samples at temperature 1.0, so a rerun gives a different answer and possibly a different
number of calls. The new trace appears in `results\<run-id>\` and `results\<run-id>.jsonl`.
