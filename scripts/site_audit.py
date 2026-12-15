#!/usr/bin/env python3
"""
site_audit.py - Site-level quality audit for human-article-writer.

Detects keyword cannibalization and cross-article structural similarity
across articles in assets/site-profile.md. Helps prevent thin/templated
content across a site.

Usage:
    python scripts/site_audit.py --profile assets/site-profile.md [--articles examples/*.md]

Exit code:
    0 if audit completes
    2 if profile not found or invalid args
"""
import argparse
import json as json_mod
import pathlib
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = pathlib.Path(__file__).resolve().parent
REPO_ROOT = HERE.parent

# Stop words for keyword extraction
STOP_WORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "as", "is", "are", "was", "were", "be",
    "been", "being", "have", "has", "had", "do", "does", "did", "will",
    "would", "could", "should", "may", "might", "must", "shall", "can",
    "this", "that", "these", "those", "i", "you", "he", "she", "it",
    "we", "they", "me", "him", "her", "us", "them", "my", "your", "his",
    "her", "its", "our", "their", "mine", "yours", "hers", "ours",
    "theirs", "am", "not", "no", "yes", "if", "then", "else", "when",
    "where", "why", "how", "all", "any", "both", "each", "few", "more",
    "most", "other", "some", "such", "own", "same", "so", "than", "too",
    "very", "just", "now",
}


def words(text):
    """Simple word tokenizer."""
    return re.findall(r"[a-zA-Z\u0900-\u097F\u0980-\u0DFF\u0E00-\u0E7F\u4E00-\u9FFF\u3400-\u4DBF\u3040-\u309F\u30A0-\u30FF\uAC00-\uD7AF\u1100-\u11FF]+", text.lower())


def extract_keywords(text, max_keywords=8):
    """Extract candidate keywords from text (non-stop words, length >= 4)."""
    wlist = words(text)
    freq = {}
    for w in wlist:
        if len(w) >= 4 and w not in STOP_WORDS:
            freq[w] = freq.get(w, 0) + 1
    # Return top keywords by frequency
    sorted_kw = sorted(freq.items(), key=lambda x: -x[1])
    return [kw for kw, _ in sorted_kw[:max_keywords]]


def parse_profile(profile_path):
    """Parse assets/site-profile.md for site name, domain, tools, article queue."""
    text = profile_path.read_text(encoding="utf-8")
    profile = {
        "site_name": "",
        "domain": "",
        "tools": [],
        "audience": "",
        "article_queue": [],
    }

    # Site name
    m = re.search(r"#\s+(.+)", text)
    if m:
        profile["site_name"] = m.group(1).strip()

    # Domain: extract from "Name / URL: Name (https://example.com)" line
    m = re.search(r"Name / URL:\s*[^(]*\(\s*(https?://[^)]+)\)", text, re.I)
    if m:
        from urllib.parse import urlparse
        profile["domain"] = urlparse(m.group(1)).netloc
    else:
        # Fallback: look for any URL in the profile
        m = re.search(r"https?://([^\s/]+)", text)
        if m:
            profile["domain"] = m.group(1)

    # Tools
    tool_section = False
    for line in text.splitlines():
        if re.search(r"tools?", line, re.I) and (":" in line or "#" in line):
            tool_section = True
            continue
        if tool_section:
            if line.strip().startswith("#"):
                tool_section = False
                continue
            m = re.match(r"[-*]\s*(.+)", line.strip())
            if m:
                profile["tools"].append(m.group(1).strip())

    # Article queue (lines with - or * that look like article titles)
    in_queue = False
    for line in text.splitlines():
        if re.search(r"article|queue|pipeline|planned", line, re.I):
            in_queue = True
            continue
        if in_queue:
            if line.strip().startswith("#"):
                in_queue = False
                continue
            m = re.match(r"[-*]\s*(.+)", line.strip())
            if m:
                profile["article_queue"].append(m.group(1).strip())

    return profile


def extract_article_keywords(article_path):
    """Extract primary keyword and section headings from an article."""
    text = article_path.read_text(encoding="utf-8")

    # Title (first H1)
    title = ""
    m = re.search(r"^#\s+(.+)$", text, re.M)
    if m:
        title = m.group(1).strip()

    # H2 headings
    headings = re.findall(r"^##\s+(.+)$", text, re.M)

    # Primary keyword: most frequent non-stop word from title + headings + first paragraph
    sample = title + " " + " ".join(headings)
    # Add first 200 words of body
    body_match = re.search(r"^#\s+.+\n\n(.+?)(?=\n##|\Z)", text, re.S | re.M)
    if body_match:
        sample += " " + body_match.group(1)[:500]

    keywords = extract_keywords(sample, max_keywords=5)
    primary = keywords[0] if keywords else ""

    return {
        "path": str(article_path),
        "title": title,
        "headings": headings,
        "keywords": keywords,
        "primary_keyword": primary,
    }


def jaccard_similarity(set1, set2):
    """Jaccard similarity between two sets."""
    if not set1 and not set2:
        return 0.0
    union = len(set1 | set2)
    if union == 0:
        return 0.0
    return len(set1 & set2) / union


def structural_similarity(headings1, headings2):
    """Compare section shapes between two articles."""
    if not headings1 or not headings2:
        return 0.0
    set1 = set(h.lower() for h in headings1)
    set2 = set(h.lower() for h in headings2)
    return jaccard_similarity(set1, set2)


def audit(profile_path, article_paths):
    """Run site-level audit."""
    profile = parse_profile(profile_path)

    articles = []
    for apath in article_paths:
        p = pathlib.Path(apath)
        if p.exists():
            articles.append(extract_article_keywords(p))

    results = {
        "profile": profile,
        "articles": articles,
        "cannibalization": [],
        "structural_similarity": [],
    }

    # Cannibalization: compare primary keywords between article pairs
    for i in range(len(articles)):
        for j in range(i + 1, len(articles)):
            a1, a2 = articles[i], articles[j]
            kw1 = set(a1["keywords"])
            kw2 = set(a2["keywords"])
            overlap = kw1 & kw2
            if overlap:
                sim = jaccard_similarity(kw1, kw2)
                results["cannibalization"].append({
                    "article1": a1["path"],
                    "article2": a2["path"],
                    "keyword1": a1["primary_keyword"],
                    "keyword2": a2["primary_keyword"],
                    "overlap": sorted(overlap),
                    "similarity": round(sim, 3),
                    "severity": "high" if sim > 0.5 else ("medium" if sim > 0.3 else "low"),
                })

    # Structural similarity: compare section shapes
    for i in range(len(articles)):
        for j in range(i + 1, len(articles)):
            a1, a2 = articles[i], articles[j]
            sim = structural_similarity(a1["headings"], a2["headings"])
            if sim > 0.3:
                results["structural_similarity"].append({
                    "article1": a1["path"],
                    "article2": a2["path"],
                    "similarity": round(sim, 3),
                    "shared_headings": sorted(
                        set(h.lower() for h in a1["headings"])
                        & set(h.lower() for h in a2["headings"])
                    ),
                    "severity": "high" if sim > 0.6 else ("medium" if sim > 0.4 else "low"),
                })

    return results


def main():
    ap = argparse.ArgumentParser(
        description="Site-level quality audit for human-article-writer"
    )
    ap.add_argument("--profile", required=True,
                    help="Path to assets/site-profile.md")
    ap.add_argument("--articles", nargs="+", required=True,
                    help="Article markdown files to audit")
    ap.add_argument("--json", action="store_true",
                    help="Output results as JSON")
    args = ap.parse_args()

    profile_path = pathlib.Path(args.profile)
    if not profile_path.exists():
        print(f"Error: profile not found: {profile_path}", file=sys.stderr)
        sys.exit(2)

    results = audit(profile_path, args.articles)

    if args.json:
        print(json_mod.dumps(results, indent=2, ensure_ascii=False))
    else:
        print(f"=== Site Audit: {profile_path} ===")
        print(f"Site: {results['profile']['site_name']} | "
              f"Domain: {results['profile']['domain']}")
        print(f"Articles audited: {len(results['articles'])}")
        print()

        if results["cannibalization"]:
            print("Keyword Cannibalization:")
            for c in results["cannibalization"]:
                print(f"  {c['article1']} <-> {c['article2']}")
                print(f"    Keywords: {c['keyword1']} vs {c['keyword2']}")
                print(f"    Overlap: {c['overlap']} (similarity={c['similarity']}, {c['severity']})")
            print()
        else:
            print("Keyword cannibalization: none detected")
            print()

        if results["structural_similarity"]:
            print("Cross-Article Structural Similarity:")
            for s in results["structural_similarity"]:
                print(f"  {s['article1']} <-> {s['article2']}")
                print(f"    Similarity: {s['similarity']} ({s['severity']})")
                if s["shared_headings"]:
                    print(f"    Shared: {s['shared_headings']}")
            print()
        else:
            print("Structural similarity: none detected")
            print()

        # Recommendations
        print("Recommendations:")
        if results["cannibalization"]:
            print("  - Merge or differentiate articles competing for the same keywords")
            print("  - Assign unique primary keywords to each article")
        if results["structural_similarity"]:
            print("  - Vary section shapes, openings, and opinion phrasing between articles")
            print("  - Avoid templated article structures")
        if not results["cannibalization"] and not results["structural_similarity"]:
            print("  - Site structure looks healthy. Keep varying angles between articles.")

    sys.exit(0)


if __name__ == "__main__":
    main()
