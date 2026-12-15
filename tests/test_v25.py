#!/usr/bin/env python3
"""
Tests for the 2.5.0 additions: structure modes, claims gate, specificity checks, pack audit,
benchmark metrics, claims hook, and version consistency.

Run:
    python -m unittest discover tests
"""
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import audit_packs  # noqa: E402
import check_article  # noqa: E402
import run_benchmark  # noqa: E402


def run(script, *args, stdin=None):
    return subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)],
                          capture_output=True, text=True, input=stdin)


def write(tmp, name, text):
    p = pathlib.Path(tmp) / name
    p.write_text(text, encoding="utf-8")
    return p


RICH_DRAFT = """# Notes

I like lists, honestly.

## Part

- one thing here
- two things here

### Sub

**bold** text with 5 items.
"""


class TestStructureMode(unittest.TestCase):
    def test_plain_flags_lists_bold_and_h3(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run("check_article.py", write(tmp, "a.md", RICH_DRAFT), "--json")
            data = json.loads(r.stdout)
            joined = " ".join(data["fix"] + data["check"])
            self.assertIn("bullet point", joined)
            self.assertIn("bold text", joined)
            self.assertIn("H3", joined)
            self.assertEqual(r.returncode, 1)

    def test_rich_allows_lists_bold_and_h3(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run("check_article.py", write(tmp, "a.md", RICH_DRAFT), "--json", "--structure", "rich")
            data = json.loads(r.stdout)
            joined = " ".join(data["fix"] + data["check"])
            self.assertNotIn("bullet point", joined)
            self.assertNotIn("bold text", joined)
            self.assertNotIn("H3", joined)

    def test_rich_still_blocks_banned_phrases_and_em_dashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            draft = "# T\n\nIntro here.\n\n## A\n\n- Furthermore this works \u2014 really.\n"
            r = run("check_article.py", write(tmp, "a.md", draft), "--json", "--structure", "rich")
            data = json.loads(r.stdout)
            self.assertTrue(any("furthermore" in f for f in data["fix"]))
            self.assertTrue(any("em dash" in f for f in data["fix"]))

    def test_rich_allows_conclusion_heading_plain_blocks_it(self):
        draft = "# T\n\nIntro here.\n\n## Conclusion\n\nSome closing words about the build.\n"
        with tempfile.TemporaryDirectory() as tmp:
            f = write(tmp, "a.md", draft)
            plain = json.loads(run("check_article.py", f, "--json").stdout)
            rich = json.loads(run("check_article.py", f, "--json", "--structure", "rich").stdout)
            self.assertTrue(any("conclusion" in x for x in plain["fix"]))
            self.assertFalse(any("conclusion" in x for x in rich["fix"]))


class TestRemovedFlags(unittest.TestCase):
    def test_dead_flags_are_gone(self):
        for flag in ("--voice-profile", "--domain"):
            r = run("check_article.py", "-", flag, "x", stdin="# T\n")
            self.assertEqual(r.returncode, 2, f"{flag} should be rejected as unknown")

    def test_every_declared_flag_is_used(self):
        src = (SCRIPTS / "check_article.py").read_text(encoding="utf-8")
        for dest in re.findall(r'ap\.add_argument\("--([a-z-]+)"', src):
            if dest in ("version",):
                continue
            attr = dest.replace("-", "_")
            self.assertRegex(src, rf"\ba\.{attr}\b", f"--{dest} is declared but never read")


class TestSpecificity(unittest.TestCase):
    GENERIC = """Docker builds matter to every team.

## Layers

Docker builds an image one layer at a time. When one step changes every later step runs again. Many teams copy everything first. A better habit is to copy dependency files first. Teams that adopt this usually see a noticeable improvement. It is a small change with a large payoff. It is a powerful technique that every team should consider. It makes builds faster. It also helps with cost. It keeps images clean.
"""

    def test_generic_filler_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = json.loads(run("check_article.py", write(tmp, "g.md", self.GENERIC), "--json").stdout)
            joined = " ".join(data["check"])
            self.assertIn("generic claim", joined)
            self.assertIn("low specificity", joined)

    def test_concrete_text_is_not_flagged(self):
        sample = (ROOT / "examples" / "with-notes-how-to.md")
        data = json.loads(run("check_article.py", sample, "--json").stdout)
        joined = " ".join(data["check"])
        self.assertNotIn("low specificity", joined)
        self.assertNotIn("generic claim", joined)

    def test_is_concrete_helper(self):
        self.assertTrue(check_article.is_concrete("It took 40 seconds."))
        self.assertTrue(check_article.is_concrete("Run `git reflog` first."))
        self.assertTrue(check_article.is_concrete("I moved the jar to the router."))
        self.assertTrue(check_article.is_concrete("Then Docker replays the layers."))
        self.assertFalse(check_article.is_concrete("It makes builds faster and cleaner."))


class TestClaimsGate(unittest.TestCase):
    def test_passes_with_valid_sidecar(self):
        r = run("check_article.py", ROOT / "examples" / "claims-demo.md", "--claims-gate")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_fails_with_book_summary_sidecar(self):
        r = run("check_article.py", ROOT / "examples" / "failing-secondary-source.md", "--claims-gate")
        self.assertEqual(r.returncode, 1)
        self.assertIn("claims-gate", r.stdout)

    def test_missing_sidecar_fails_when_numbers_present(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = write(tmp, "n.md", "# T\n\nIntro line.\n\n## A\n\nBuilds dropped by 45% last month.\n")
            r = run("check_article.py", f, "--claims-gate", "--json")
            data = json.loads(r.stdout)
            self.assertFalse(data["passed"])
            self.assertTrue(any("claims-gate" in x for x in data["fix"]))

    def test_no_numbers_no_sidecar_is_fine(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = write(tmp, "n.md", "# T\n\nI like plain builds.\n\n## A\n\nNothing measured in here at all.\n")
            data = json.loads(run("check_article.py", f, "--claims-gate", "--json").stdout)
            self.assertFalse(any("claims-gate" in x for x in data["fix"]))

    def test_stdin_with_claims_gate_is_rejected_cleanly(self):
        r = run("check_article.py", "-", "--claims-gate", "--json", stdin="# T\n\nHi.\n\n## A\n\nText.\n")
        self.assertIn("claims-gate", r.stdout)


class TestClaimsHook(unittest.TestCase):
    def test_good_article_with_sidecar_passes(self):
        r = run("claims_hook.py", ROOT / "examples" / "claims-demo.md")
        self.assertEqual(r.returncode, 0)

    def test_failing_article_fails(self):
        r = run("claims_hook.py", ROOT / "examples" / "failing-secondary-source.md")
        self.assertEqual(r.returncode, 1)

    def test_sidecars_and_unsidecarred_files_are_skipped(self):
        r = run("claims_hook.py", ROOT / "examples" / "claims-demo.claims.md", ROOT / "README.md")
        self.assertEqual(r.returncode, 0)


class TestLintHook(unittest.TestCase):
    def test_all_bundled_examples_pass_through_the_hook(self):
        files = sorted(str(p) for p in (ROOT / "examples").glob("*.md"))
        r = run("lint_hook.py", *files)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_hook_fails_on_a_bad_article(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = write(tmp, "bad.md", "# T\n\nIn conclusion, it is crucial.\n\n## A\n\nFurthermore this works.\n")
            self.assertEqual(run("lint_hook.py", f).returncode, 1)


class TestPackAudit(unittest.TestCase):
    def test_all_packs_live_and_clean(self):
        report, errors = audit_packs.audit(min_phrases=20)
        self.assertEqual(errors, [])
        self.assertEqual(len(report), 34)

    def test_no_dead_packs_regression(self):
        for lang in check_article.get_available_languages():
            hard, soft = check_article.load_phrases(lang)
            self.assertTrue(hard or soft, f"{lang} pack loads zero phrases")

    def test_pipe_format_packs_actually_flag(self):
        phrase = "v dnešním uspěchaném světě"
        with tempfile.TemporaryDirectory() as tmp:
            f = write(tmp, "cs.md", f"# T\n\nUvod.\n\n## Sekce\n\n{phrase} je to dulezite.\n")
            data = json.loads(run("check_article.py", f, "--lang", "cs", "--json").stdout)
            self.assertTrue(any("banned phrase" in x for x in data["fix"]))

    def test_common_words_are_not_hard_banned_in_english(self):
        hard, _ = check_article.load_phrases("en")
        for word in ("unlock", "navigate", "landscape", "journey", "overall", "robust"):
            self.assertNotIn(word, hard, f"{word} has legitimate technical uses, keep it soft")

    def test_legit_technical_use_is_not_a_fix(self):
        draft = ("# T\n\nBiometric unlock saved my relatives.\n\n## Setup\n\n"
                 "Go to Settings and navigate to Security. Turn on biometric unlock there.\n")
        with tempfile.TemporaryDirectory() as tmp:
            data = json.loads(run("check_article.py", write(tmp, "t.md", draft), "--json").stdout)
            self.assertEqual(data["fix"], [])

    def test_french_idioms_are_not_flagged_as_ai(self):
        draft = "# T\n\nJ'étais dans la lune.\n\n## Mon avis\n\nParfois il faut faire d'une pierre deux coups.\n"
        with tempfile.TemporaryDirectory() as tmp:
            data = json.loads(run("check_article.py", write(tmp, "f.md", draft), "--lang", "fr", "--json").stdout)
            joined = " ".join(data["fix"] + data["check"])
            self.assertNotIn("pierre deux coups", joined)
            self.assertNotIn("dans la lune", joined)

    def test_restored_real_tells_still_caught(self):
        draft = "# T\n\nIntro.\n\n## A\n\nCette méthode est la pierre angulaire de tout.\n"
        with tempfile.TemporaryDirectory() as tmp:
            data = json.loads(run("check_article.py", write(tmp, "f.md", draft), "--lang", "fr", "--json").stdout)
            self.assertIn("pierre angulaire", " ".join(data["check"] + data["fix"]))


class TestBenchmark(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = pathlib.Path(cls.tmp.name) / "results.json"
        cls.proc = run("run_benchmark.py", "--corpus", ROOT / "benchmarks", "--output", cls.out, "--check")
        cls.data = json.loads(cls.out.read_text(encoding="utf-8"))
        cls.m = cls.data["metrics"]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_core_corpus_has_no_regressions(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stdout)
        self.assertEqual(self.m["misclassified"], [])
        self.assertEqual(self.m["errors"], [])

    def test_corpus_is_big_enough_to_mean_something(self):
        c = self.m["counts"]
        for cat in ("human", "raw_llm", "skill_assisted"):
            self.assertGreaterEqual(c[cat], 8, cat)
        self.assertGreaterEqual(c["adversarial"], 5)

    def test_raw_llm_fixtures_really_have_fix_items(self):
        for item in self.data["categories"]["raw_llm"]:
            self.assertGreater(len(item["checker"]["fix"]), 0, item["file"])

    def test_precision_and_recall_are_separate_formulas(self):
        m = self.m
        self.assertEqual(m["precision"], round(m["true_positives"] / (m["true_positives"] + m["false_positives"]), 3))
        self.assertEqual(m["recall"], round(m["true_positives"] / (m["true_positives"] + m["false_negatives"]), 3))

    def test_adversarial_set_reports_known_misses_honestly(self):
        self.assertLess(self.m["adversarial_recall_with_specificity"], 1.0)

    def test_crash_is_an_error_not_a_verdict(self):
        item = {"file": "x.md", "checker": {"passed": None, "fix": [], "check": [], "error": "boom"}}
        m = run_benchmark.compute_metrics({"raw_llm": [item], "human": [], "skill_assisted": []})
        self.assertEqual(m["errors"], ["x.md"])

    def test_checker_exit_1_output_is_still_parsed(self):
        res = run_benchmark.run_checker(ROOT / "benchmarks" / "fixtures" / "raw_llm" / "llm-01.md")
        self.assertIs(res["passed"], False)
        self.assertGreater(len(res["fix"]), 5)

    def test_shipped_results_match_a_fresh_run(self):
        shipped = json.loads((ROOT / "benchmarks" / "results.json").read_text(encoding="utf-8"))["metrics"]
        for key in ("precision", "recall", "f1", "false_positive_rate", "adversarial_recall_with_specificity"):
            self.assertEqual(shipped[key], self.m[key], f"benchmarks/results.json is stale for {key}, re-run run_benchmark.py")


class TestVersionConsistency(unittest.TestCase):
    def test_versions_agree_everywhere(self):
        v = check_article.__version__
        pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        init = (SCRIPTS / "__init__.py").read_text(encoding="utf-8")
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn(f'version = "{v}"', pyproject)
        self.assertRegex(skill, rf'version:\s*"?{re.escape(v)}"?')
        self.assertIn(f'__version__ = "{v}"', init)
        self.assertRegex(changelog, rf"## \[{re.escape(v)}\]")

    def test_cli_version_flag(self):
        r = run("check_article.py", "--version")
        self.assertIn(check_article.__version__, r.stdout)

    def test_sarif_uses_the_shared_version(self):
        r = run("check_article.py", "-", "--sarif", stdin="# T\n\nIntro.\n\n## A\n\nText here.\n")
        self.assertEqual(json.loads(r.stdout)["runs"][0]["tool"]["driver"]["version"], check_article.__version__)


class TestSkillMetadata(unittest.TestCase):
    def setUp(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.front = text.split("---")[1]
        self.body = text.split("---", 2)[2]

    def test_required_fields_and_limits(self):
        self.assertRegex(self.front, r"(?m)^name:\s*human-article-writer\s*$")
        desc = re.search(r"(?m)^description:\s*(.+)$", self.front).group(1)
        self.assertLessEqual(len(desc), 1024)
        self.assertGreater(len(desc), 100)

    def test_frontmatter_follows_the_agent_skills_shape(self):
        self.assertRegex(self.front, r'(?m)^compatibility:\s*\S.+$')          # a string, not a list
        self.assertNotRegex(self.front, r"(?m)^compatibility:\s*$")
        self.assertRegex(self.front, r"(?m)^allowed-tools:\s*\S.+$")           # a space-delimited string
        self.assertNotRegex(self.front, r"(?m)^\s+-\s")                         # no YAML lists anywhere

    def test_skill_md_stays_lean(self):
        self.assertLess(len(self.body.splitlines()), 500)

    def test_every_referenced_file_exists(self):
        for rel in set(re.findall(r"`((?:references|scripts|assets|docs|examples)/[\w./<>-]+?)`", self.body)):
            if "<" in rel or "*" in rel:
                continue
            self.assertTrue((ROOT / rel).exists(), f"SKILL.md points at missing file: {rel}")


if __name__ == "__main__":
    unittest.main()
