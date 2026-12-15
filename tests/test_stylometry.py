#!/usr/bin/env python3
"""Unit tests for check_stylometry.py"""
import sys
import unittest

sys.path.insert(0, "scripts")
from check_stylometry import words, sentences, delta_adj, paragraph_burstiness_cv


class TestStylometryTokenization(unittest.TestCase):
    """Test CJK/Indic tokenization in stylometry words()."""

    def test_english_words(self):
        self.assertEqual(words("Hello world test"), ["hello", "world", "test"])

    def test_hindi_words(self):
        self.assertEqual(words("यह एक परीक्षण है"), ["यह", "एक", "परीक्षण", "है"])

    def test_chinese_words_split_into_chars(self):
        self.assertEqual(words("总而言之这是一个好工具"),
                         ["总", "而", "言", "之", "这", "是", "一", "个", "好", "工", "具"])

    def test_japanese_words_split_into_chars(self):
        result = words("つまり結論としてこれは便利です")
        self.assertEqual(len(result), 15)
        self.assertIn("結", result)
        self.assertIn("論", result)

    def test_bengali_words(self):
        result = words("কনটেইনারে রাখুন")
        self.assertEqual(len(result), 2)
        self.assertIn("কনটেইনারে", result)


class TestStylometrySentences(unittest.TestCase):
    """Test sentence splitting."""

    def test_english(self):
        sents = sentences("Hello world. This is a test. Goodbye!")
        self.assertEqual(len(sents), 3)

    def test_cjk(self):
        sents = sentences("したがって結論です。これは便利です。")
        self.assertEqual(len(sents), 2)


class TestStylometryDeltaAdj(unittest.TestCase):
    """Test adjacent sentence rhythm delta."""

    def test_single_sentence(self):
        self.assertEqual(delta_adj(["Hello world"]), [])

    def test_two_sentences(self):
        deltas = delta_adj(["Hello world", "This is a longer sentence here"])
        self.assertEqual(len(deltas), 1)
        self.assertEqual(deltas[0], 4)  # 6 vs 2 words -> diff 4


class TestStylometryParagraphCV(unittest.TestCase):
    """Test paragraph burstiness CV."""

    def test_uniform_sentences(self):
        para = "One two three. One two three. One two three."
        result = paragraph_burstiness_cv([para])
        self.assertEqual(len(result), 1)
        # All sentences same length -> CV should be 0
        self.assertAlmostEqual(result[0]["cv"], 0.0, places=2)

    def test_varied_sentences(self):
        para = "Short. This is a much longer sentence with more words in it."
        result = paragraph_burstiness_cv([para])
        self.assertEqual(len(result), 1)
        self.assertGreater(result[0]["cv"], 0)


if __name__ == "__main__":
    unittest.main()
