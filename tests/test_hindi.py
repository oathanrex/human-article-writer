#!/usr/bin/env python3
"""
Regression tests for Hindi / Hinglish handling (added in 2.5.1).

Covers three bugs that shipped in 2.5.0:
  1. Phrases ending in a combining mark (anusvara, vowel sign) never matched in Devanagari,
     because \\b does not see combining marks as word characters.
  2. Everyday Hinglish ("sabse pehle", "ant mein") were hard FIX items.
  3. `--lang hi` ignored the English lists even though the pack says they are loaded as a base.

Run:
    python -m unittest discover tests
"""
import pathlib
import subprocess
import sys
import tempfile
import unicodedata
import unittest

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
CHECKER_PY = SCRIPTS_DIR / "check_article.py"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import check_article  # noqa: E402


def run_checker_on(text, *args):
    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / "draft.md"
        path.write_text(text, encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(CHECKER_PY), str(path)] + list(args),
            cwd=str(ROOT_DIR), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8",
        )


def fix_section(stdout):
    """Return only the FIX block of the checker output."""
    if "FIX (must change)" not in stdout:
        return ""
    after = stdout.split("FIX (must change)", 1)[1]
    return after.split("CHECK (look and decide)", 1)[0]


class TestIndicPhraseMatching(unittest.TestCase):
    def test_phrase_ending_in_anusvara_matches(self):
        rx = check_article.phrase_regex("इस लेख में")
        self.assertIsNotNone(rx.search("इस लेख में हम जानेंगे"))

    def test_phrase_ending_in_vowel_sign_matches(self):
        rx = check_article.phrase_regex("यह कहना गलत नहीं होगा")
        self.assertIsNotNone(rx.search("अंत में यह कहना गलत नहीं होगा कि मेहनत ज़रूरी है।"))

    def test_phrase_does_not_match_inside_a_longer_word(self):
        self.assertIsNone(check_article.phrase_regex("निष्कर्ष").search("अनिष्कर्ष"))
        self.assertIsNone(check_article.phrase_regex("अंत में").search("अंत मेंढक"))

    def test_other_indic_script_phrase_ending_in_vowel_sign(self):
        rx = check_article.phrase_regex("এই নিবন্ধে")
        self.assertIsNotNone(rx.search("এই নিবন্ধে আমরা দেখব"))

    def test_latin_matching_is_unchanged(self):
        self.assertIsNotNone(check_article.phrase_regex("delve").search("he delves into it"))
        self.assertIsNotNone(check_article.phrase_regex("in conclusion").search("In conclusion, yes."))
        self.assertIsNone(check_article.phrase_regex("in conclusion").search("in conclusions"))

    def test_nukta_forms_match_each_other_through_the_cli(self):
        composed = "\u095a"      # ग़ as one code point
        decomposed = "\u0917\u093c"  # ग + nukta
        for form in (composed, decomposed):
            text = (
                "मेरा फ़ोन कल बंद हो गया था।\n\n"
                "## फ़ोन की समस्या\n\n"
                "यह कहना " + form + "लत नहीं होगा कि बैटरी पुरानी थी।\n"
            )
            res = run_checker_on(text, "--lang", "hi", "--no-notes")
            self.assertIn("यह कहना", fix_section(res.stdout), f"nukta form {form!r} not flagged:\n{res.stdout}")


class TestHindiPack(unittest.TestCase):
    def test_pack_has_devanagari_and_romanized_hard_entries(self):
        hard, soft = check_article.load_phrases("hi")
        self.assertIn("आज के डिजिटल युग में", hard)
        self.assertIn("aiye jaante hain", hard)
        self.assertGreaterEqual(len(hard), 40)

    def test_everyday_hinglish_phrases_are_not_hard(self):
        hard, _ = check_article.load_phrases("hi")
        for phrase in ("ant mein", "sabse pehle", "aakhir mein", "beshak", "koi shak nahi"):
            self.assertNotIn(phrase, hard)

    def test_sabse_pehle_is_not_flagged_at_all(self):
        res = run_checker_on(
            "Maine sabse pehle apna phone restart kiya, phir Settings kholi.\n\n"
            "## Battery check\n\nBattery wala section dekho aur sabse zyada kha raha app band kar do.\n",
            "--lang", "hi", "--no-notes",
        )
        self.assertNotIn("sabse pehle", res.stdout)

    def test_ant_mein_is_a_check_not_a_fix(self):
        res = run_checker_on(
            "Ant mein battery 20 percent pe hi atki rahi.\n\n## Settings\n\nSettings kholo aur Battery dekho.\n",
            "--lang", "hi", "--no-notes",
        )
        self.assertNotIn("ant mein", fix_section(res.stdout))

    def test_no_duplicates_between_hard_and_soft(self):
        hard, soft = check_article.load_phrases("hi")
        self.assertEqual(set(hard) & set(soft), set())


class TestEnglishBaseForHinglish(unittest.TestCase):
    def test_hindi_gets_english_lists(self):
        hard, soft = check_article.load_phrases_with_base("hi")
        self.assertIn("delve", hard)
        self.assertIn("आज के डिजिटल युग में", hard)
        self.assertEqual(len(hard), len(set(hard)))

    def test_pack_itself_is_not_modified(self):
        hard, _ = check_article.load_phrases("hi")
        self.assertNotIn("delve", hard)

    def test_other_languages_do_not_get_english_lists(self):
        hard, _ = check_article.load_phrases_with_base("es")
        self.assertNotIn("delve", hard)

    def test_cli_flags_english_tells_in_hinglish(self):
        res = run_checker_on(
            "Aaj sab kehte hain ki AI ek game-changer hai, aur hume isme delve karna chahiye.\n\n"
            "## Pehla step\n\nPhone kholo aur Settings mein jao.\n",
            "--lang", "hi", "--no-notes",
        )
        block = fix_section(res.stdout)
        self.assertIn('banned phrase "game-changer"', block)
        self.assertIn('banned phrase "delve"', block)
        self.assertEqual(res.returncode, 1)


class TestHindiCli(unittest.TestCase):
    def test_devanagari_ai_opener_is_a_fix(self):
        res = run_checker_on(
            "आज के डिजिटल युग में कंटेंट लिखना बहुत ज़रूरी है। इस लेख में हम सीखेंगे कि शुरुआत कैसे करें।\n\n"
            "## शुरुआत\n\nअपना लक्ष्य लिखो और रोज़ दस मिनट अभ्यास करो।\n",
            "--lang", "hi", "--no-notes",
        )
        block = fix_section(res.stdout)
        self.assertIn('banned phrase "आज के डिजिटल युग में"', block)
        self.assertIn('banned phrase "इस लेख में"', block)
        self.assertEqual(res.returncode, 1)

    def test_bundled_hindi_example_still_clean(self):
        res = subprocess.run(
            [sys.executable, str(CHECKER_PY), "examples/hindi-article.md", "--lang", "hi", "--no-notes"],
            cwd=str(ROOT_DIR), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
        )
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertIn("Clean.", res.stdout)

    def test_precomposed_and_decomposed_pack_entries_normalize_the_same(self):
        a = unicodedata.normalize("NFC", "\u095a\u0932\u0924")
        b = unicodedata.normalize("NFC", "\u0917\u093c\u0932\u0924")
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
