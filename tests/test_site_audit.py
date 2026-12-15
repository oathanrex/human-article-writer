#!/usr/bin/env python3
"""Unit tests for site_audit.py"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, "scripts")
from site_audit import parse_profile, extract_keywords, jaccard_similarity, structural_similarity


class TestSiteAuditProfileParsing(unittest.TestCase):
    """Test site profile parsing."""

    def test_domain_extraction(self):
        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp) / "site-profile.md"
            profile.write_text(
                "# Test Site\n"
                "- Name / URL: MySite (https://mysite.example.com)\n"
                "- Audience: Developers\n",
                encoding="utf-8",
            )
            result = parse_profile(profile)
            self.assertEqual(result["domain"], "mysite.example.com")
            self.assertEqual(result["site_name"], "Test Site")

    def test_domain_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp) / "site-profile.md"
            profile.write_text(
                "# Test Site\n"
                "Visit https://fallback.example.com for more\n",
                encoding="utf-8",
            )
            result = parse_profile(profile)
            self.assertEqual(result["domain"], "fallback.example.com")


class TestSiteAuditKeywords(unittest.TestCase):
    """Test keyword extraction."""

    def test_extract_keywords(self):
        text = "Debugging slow docker builds in local development"
        keywords = extract_keywords(text)
        self.assertIn("debugging", keywords)
        self.assertIn("docker", keywords)
        self.assertNotIn("in", keywords)  # stop word
        self.assertNotIn("is", keywords)  # stop word


class TestSiteAuditSimilarity(unittest.TestCase):
    """Test similarity functions."""

    def test_jaccard_identical(self):
        self.assertEqual(jaccard_similarity({"a", "b", "c"}, {"a", "b", "c"}), 1.0)

    def test_jaccard_disjoint(self):
        self.assertEqual(jaccard_similarity({"a", "b"}, {"c", "d"}), 0.0)

    def test_structural_similarity(self):
        h1 = ["Introduction", "Main Content", "Conclusion"]
        h2 = ["Introduction", "Main Content", "Summary"]
        sim = structural_similarity(h1, h2)
        self.assertEqual(sim, 0.5)  # 2 shared out of 4 unique


if __name__ == "__main__":
    unittest.main()
