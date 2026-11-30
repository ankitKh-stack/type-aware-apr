"""Unit tests for the parts of the pipeline that need no Docker and no API key.

Run from the repo root:  python -m unittest discover -s tests -v
(run_all.bat runs them first.)
"""
import json
import unittest
from pathlib import Path

from src.ast_tools import parse_source, find_function
from src.classifier import PASS, SAME_FAILURE, NEW_FAILURE, TIMEOUT, INFRA_ERROR, classify
from src.failure_info import MARKER, parse_testcases, build_failure_record
from src.patch_applier import apply_patch
from src.prompts import build_prompt, build_feedback, build_clue_blocks, function_source
from src.clues import ClueResult
from src.response_parser import parse_response, INVALID_OUTPUT, SYNTAX_ERROR, SIGNATURE_VIOLATION

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures" / "requests-3179"
F = "`" * 3


def load_bug(bug_id="requests-3179"):
    return json.loads((ROOT / "bugs" / f"{bug_id}.json").read_text(encoding="utf-8"))


def buggy_source(bug):
    return (ROOT / bug["buggy_file"]).read_text(encoding="utf-8")


def junit(cases):
    """Fake container output: the marker plus a JUnit XML with the given (name, status, message)."""
    body = []
    for name, status, message in cases:
        inner = ""
        if status == "failed":
            inner = f'<failure message="{message}">tb</failure>'
        elif status == "error":
            inner = f'<error message="{message}">tb</error>'
        body.append(f'<testcase classname="t" name="{name}">{inner}</testcase>')
    return "noise\n" + MARKER + "\n<testsuite>" + "".join(body) + "</testsuite>"


class ResponseParserTests(unittest.TestCase):
    def setUp(self):
        self.bug = load_bug()
        self.original = find_function(parse_source(buggy_source(self.bug)), "Response", "json")

    def test_valid_answer_with_text_around(self):
        r = parse_response(f"Here is the fix:\n{F}python\ndef json(self, **kwargs):\n    return 1\n{F}\nDone.", self.original)
        self.assertIsNone(r["category"])
        self.assertTrue(r["function_source"].startswith("def json(self, **kwargs):"))

    def test_no_code_block(self):
        self.assertEqual(parse_response("The bug is in the length check.", self.original)["category"], INVALID_OUTPUT)

    def test_syntax_error(self):
        self.assertEqual(parse_response(f"{F}python\ndef json(self, **kwargs)\n    return 1\n{F}", self.original)["category"], SYNTAX_ERROR)

    def test_changed_signature(self):
        self.assertEqual(parse_response(f"{F}python\ndef json(self):\n    return 1\n{F}", self.original)["category"], SIGNATURE_VIOLATION)

    def test_snippet_first_uses_first_block(self):
        # A2 rule: the first python block is used, even if a later one is complete.
        text = f"{F}python\nif self.content is None:\n{F}\n{F}python\ndef json(self, **kwargs):\n    return 1\n{F}"
        self.assertEqual(parse_response(text, self.original)["category"], SYNTAX_ERROR)

    def test_indented_method_is_dedented(self):
        r = parse_response(f"{F}python\n    def json(self, **kwargs):\n        return 1\n{F}", self.original)
        self.assertIsNone(r["category"])

    def test_real_stage1_answer(self):
        text = (FIX / "attempt_C1.md").read_text(encoding="utf-8").split("## Response", 1)[1]
        self.assertIsNone(parse_response(text, self.original)["category"])


class PatchApplierTests(unittest.TestCase):
    def test_replaces_only_the_target_and_reindents(self):
        bug = load_bug()
        source = buggy_source(bug)
        patched = apply_patch(source, "Response", "json", "def json(self, **kwargs):\n    return 42\n")
        node = find_function(parse_source(patched), "Response", "json")
        self.assertEqual(node.col_offset, 4)
        self.assertIn("return 42", function_source(patched, node))
        # the rest of the file is unchanged
        self.assertEqual(source.split("\n")[:50], patched.split("\n")[:50])
        self.assertIsNotNone(find_function(parse_source(patched), "Response", "iter_content"))

    def test_decorated_function(self):
        src = "class A:\n    @property\n    def f(self):\n        return 1\n\n    def g(self):\n        return 2\n"
        out = apply_patch(src, "A", "f", "@property\ndef f(self):\n    return 3")
        self.assertIn("        return 3", out)
        self.assertEqual(out.count("@property"), 1)
        self.assertIn("return 2", out)


class ClassifierTests(unittest.TestCase):
    bug = {"bug_exposing_tests": ["t_bug"]}
    baseline = {"baseline_passing": {"t_ok"}, "original_errors": {"t_bug": "TypeError: boom"}}

    def run_case(self, cases, timed_out=False):
        return classify({"timed_out": timed_out, "stdout": junit(cases)}, self.bug, self.baseline)

    def test_pass(self):
        self.assertEqual(self.run_case([("t_bug", "passed", ""), ("t_ok", "passed", "")]), PASS)

    def test_same_failure(self):
        self.assertEqual(self.run_case([("t_bug", "failed", "TypeError: boom"), ("t_ok", "passed", "")]), SAME_FAILURE)

    def test_new_failure_on_regression(self):
        self.assertEqual(self.run_case([("t_bug", "passed", ""), ("t_ok", "failed", "AssertionError")]), NEW_FAILURE)

    def test_missing_baseline_test_counts_as_failing(self):
        self.assertEqual(self.run_case([("t_bug", "passed", "")]), NEW_FAILURE)

    def test_tests_failing_with_the_fix_are_ignored(self):
        self.assertEqual(self.run_case([("t_bug", "passed", ""), ("t_ok", "passed", ""), ("t_cert", "failed", "SSL")]), PASS)

    def test_timeout_and_infra(self):
        self.assertEqual(self.run_case([], timed_out=True), TIMEOUT)
        self.assertEqual(classify({"timed_out": False, "stdout": "no marker"}, self.bug, self.baseline), INFRA_ERROR)


class PromptTests(unittest.TestCase):
    def setUp(self):
        self.bug = load_bug()
        source = buggy_source(self.bug)
        node = find_function(parse_source(source), "Response", "json")
        self.function = function_source(source, node)
        self.failure = {"test_name": "test_response_json_when_content_is_None", "failing_line": "r.json()",
                        "error_message": "TypeError: object of type 'NoneType' has no len()"}

    def test_c1_prompt_contents(self):
        prompt = build_prompt(self.bug, self.failure, self.function, None, "C1")
        self.assertIn(F + "python\n" + self.function + "\n" + F, prompt)
        self.assertIn("tests/test_requests.py::test_response_json_when_content_is_None", prompt)
        self.assertIn("on this test line: r.json()", prompt)
        self.assertIn("TypeError: object of type 'NoneType' has no len()", prompt)
        self.assertNotIn("Runtime types", prompt)
        self.assertTrue(prompt.endswith("Do not change the function name or its parameters."))

    def test_clue_blocks_follow_the_condition(self):
        clues = {"runtime": ClueResult("in json, line 7: self.content: NoneType = None", False, None),
                 "static": ClueResult("line 4: something", False, None)}
        self.assertEqual(build_clue_blocks("C1", clues), "")
        self.assertIn("Runtime types", build_clue_blocks("C2", clues))
        self.assertNotIn("mypy", build_clue_blocks("C2", clues))
        self.assertIn("mypy", build_clue_blocks("C3", clues))
        both = build_clue_blocks("C4", clues)
        self.assertIn("Runtime types", both); self.assertIn("mypy", both)

    def test_empty_clue_gives_the_c1_prompt(self):
        empty = {"static": ClueResult("", False, None)}
        self.assertEqual(build_prompt(self.bug, self.failure, self.function, empty, "C3"),
                         build_prompt(self.bug, self.failure, self.function, None, "C1"))

    def test_feedback_messages(self):
        self.assertIn("still does not fix", build_feedback(SAME_FAILURE))
        self.assertIn("t_x", build_feedback(NEW_FAILURE, {"test_name": "t_x", "error_message": "E"}))
        self.assertIn("could not be used: bad", build_feedback(SYNTAX_ERROR, reason="bad"))


class FailureInfoTests(unittest.TestCase):
    def test_parse_and_record(self):
        xml = junit([("t_ok", "passed", ""), ("t_bug", "failed", "TypeError: boom")]).split(MARKER, 1)[1]
        cases = parse_testcases(xml)
        self.assertEqual([c["status"] for c in cases], ["passed", "failed"])
        record = build_failure_record(cases, ["t_bug"])
        self.assertEqual(record["test_name"], "t_bug")
        self.assertEqual(record["error_message"], "TypeError: boom")


if __name__ == "__main__":
    unittest.main()
