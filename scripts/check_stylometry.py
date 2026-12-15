#!/usr/bin/env python3
"""
check_stylometry.py - Stylometric diagnostics for human-article-writer.

Computes structural signals that distinguish human writing from AI-generated
prose. These are diagnostic indicators (CHECK-level), not hard pass/fail
targets — modern detectors (Turnitin AIR-1, GPTZero v3) use document-level
coherence and stylistic inconsistency, not naive burstiness.

Usage:
    python scripts/check_stylometry.py <file.md> [--json]

Exit code:
    0 if analysis completes
    2 if file not found or invalid args
"""
import argparse
import json as json_mod
import pathlib
import re
import statistics
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = pathlib.Path(__file__).resolve().parent
REFS_DIR = HERE.parent / "references"

# Word pattern (same as check_article.py for consistency)
_CJK_INDIC_THAI = (
    r"\u0900-\u097F"   # Devanagari
    r"\u0980-\u0DFF"   # Bengali through Sinhala
    r"\u0E00-\u0E7F"   # Thai
    r"\u4E00-\u9FFF"   # CJK Unified Ideographs
    r"\u3400-\u4DBF"   # CJK Extension A
    r"\u3040-\u309F"   # Hiragana
    r"\u30A0-\u30FF"   # Katakana
    r"\uAC00-\uD7AF"   # Hangul Syllables
    r"\u1100-\u11FF"   # Hangul Jamo
)
WORD_RE = re.compile(r"[\w" + _CJK_INDIC_THAI + r"]+(?:['’][\w" + _CJK_INDIC_THAI + r"]+)?", re.UNICODE)
# CJK-only tokens (no spaces between words; each char is a token)
_CJK_RE = re.compile(r"[\u4E00-\u9FFF\u3400-\u4DBF\u3040-\u309F\u30A0-\u30FF\uAC00-\uD7AF\u1100-\u11FF]+")

SENT_SPLIT = re.compile(r"(?<=[.!?।۔])\s+(?=[^\s])|(?<=[。！？])\s*(?=[^\s])")

# Hedge words (soft epistemic markers)
HEDGE_WORDS = {
    "roughly", "approximately", "about", "around", "seems", "seem",
    "appears", "appear", "may", "might", "could", "can", "possibly",
    "probably", "perhaps", "likely", "somewhat", "rather", "quite",
    "fairly", "relatively", "mostly", "often", "usually", "generally",
    "typically", "basically", "essentially", "virtually", "practically",
    "almost", "nearly", "just", "simply", "merely", "only",
}

# Transition / announcing phrases (structural, not voice)
TRANSITION_PHRASES = {
    "in this article", "in this section", "let us now", "moving on",
    "furthermore", "moreover", "in addition", "consequently",
    "therefore", "thus", "hence", "meanwhile", "subsequently",
    "firstly", "secondly", "thirdly", "finally", "in conclusion",
    "to summarize", "to sum up", "in summary",
}

# Common function words for n-gram analysis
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
    """Tokenize text into words, splitting CJK into individual characters."""
    result = []
    for m in WORD_RE.findall(text):
        if _CJK_RE.fullmatch(m):
            result.extend(list(m))
        else:
            result.append(m.lower())
    return result


def sentences(text):
    """Split text into sentences."""
    text = re.sub(r"\s+", " ", text.strip())
    parts = [s for s in SENT_SPLIT.split(text) if s]
    return parts


def paragraphs(text):
    """Split text into paragraphs (blank-line separated)."""
    # Normalize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Split on blank lines
    parts = re.split(r"\n\s*\n", text.strip())
    return [p.strip() for p in parts if p.strip()]


def prose_only(text):
    """Remove code blocks, frontmatter, and headings; return prose paragraphs."""
    lines = text.splitlines()
    # Strip YAML frontmatter
    start = 0
    if lines and lines[0].strip() == "---":
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                start = idx + 1
                break
    lines = lines[start:]

    # Strip code blocks
    out = []
    in_code = False
    fence = None
    for line in lines:
        stripped = line.strip()
        if not in_code and (stripped.startswith("```") or stripped.startswith("~~~")):
            in_code = True
            fence = stripped[:3]
            continue
        if in_code and stripped.startswith(fence):
            in_code = False
            fence = None
            continue
        if in_code:
            continue
        # Strip headings
        if re.match(r"^#+\s+", stripped):
            continue
        out.append(line)
    return "\n".join(out)


def delta_adj(sents):
    """
    Adjacent sentence rhythm delta (Δ_adj).
    Returns list of abs(len(s[i+1]) - len(s[i])) for adjacent pairs.
    Human writing: varied deltas. AI writing: uniform deltas.
    """
    if len(sents) < 2:
        return []
    deltas = []
    for i in range(len(sents) - 1):
        w1 = len(words(sents[i]))
        w2 = len(words(sents[i + 1]))
        deltas.append(abs(w2 - w1))
    return deltas


def paragraph_burstiness_cv(paras):
    """
    Coefficient of variation of sentence lengths within each paragraph.
    Returns list of (paragraph_index, cv) for paragraphs with >= 2 sentences.
    Human writing: higher CV. AI writing: lower CV (uniform).
    """
    results = []
    for i, para in enumerate(paras):
        sents = sentences(para)
        if len(sents) < 2:
            continue
        lens = [len(words(s)) for s in sents]
        mean = statistics.mean(lens)
        if mean == 0:
            continue
        stdev = statistics.stdev(lens) if len(lens) > 1 else 0
        cv = stdev / mean
        results.append({"paragraph": i + 1, "sentences": len(sents),
                        "mean_sentence_len": round(mean, 2), "cv": round(cv, 4)})
    return results


def hedge_density(text, total_words):
    """Count hedge words per 100 words."""
    wlist = words(text)
    hedge_count = sum(1 for w in wlist if w in HEDGE_WORDS)
    if total_words == 0:
        return 0.0
    return round(hedge_count / total_words * 100, 2)


def lexical_ttr(wlist):
    """Type-token ratio: unique words / total words."""
    if not wlist:
        return 0.0
    return round(len(set(wlist)) / len(wlist), 4)


def ngram_repetition(wlist, n=3):
    """
    Repeated n-gram ratio: fraction of n-grams that appear more than once.
    Human writing: lower repetition. AI writing: higher repetition.
    """
    if len(wlist) < n:
        return 0.0
    ngrams = [" ".join(wlist[i:i + n]) for i in range(len(wlist) - n + 1)]
    if not ngrams:
        return 0.0
    counts = {}
    for ng in ngrams:
        counts[ng] = counts.get(ng, 0) + 1
    repeated = sum(1 for c in counts.values() if c > 1)
    return round(repeated / len(ngrams), 4)


def semicolon_colon_density(text, total_words):
    """
    Semicolons per 1000 words and mid-sentence colon rate.
    AI tends to overuse semicolons and mid-sentence colons.
    """
    semi_count = text.count(";")
    # Mid-sentence colon: colon not at end of line/sentence
    mid_colon = len(re.findall(r":(?=\s*\w)", text))
    if total_words == 0:
        return 0.0, 0.0
    return round(semi_count / total_words * 1000, 2), round(mid_colon / total_words * 1000, 2)


def paragraph_ending_restatement(paras):
    """
    Detect when a paragraph ends by restating its opening topic.
    Simple heuristic: compare first and last sentence word sets.
    Returns list of paragraph indices where restatement is suspected.
    """
    flagged = []
    for i, para in enumerate(paras):
        sents = sentences(para)
        if len(sents) < 2:
            continue
        first_words = set(words(sents[0])) - STOP_WORDS
        last_words = set(words(sents[-1])) - STOP_WORDS
        if not first_words or not last_words:
            continue
        overlap = len(first_words & last_words)
        union = len(first_words | last_words)
        if union == 0:
            continue
        jaccard = overlap / union
        if jaccard >= 0.5:  # High topic overlap between first and last sentence
            flagged.append({"paragraph": i + 1, "jaccard": round(jaccard, 2)})
    return flagged


def analyze(text):
    """Run all stylometric diagnostics on the given text."""
    prose = prose_only(text)
    wlist = words(prose)
    total_words = len(wlist)

    sents = sentences(prose)
    paras = paragraphs(prose)

    # Δ_adj
    adj_deltas = delta_adj(sents)
    adj_stats = {}
    if adj_deltas:
        adj_stats = {
            "mean_delta": round(statistics.mean(adj_deltas), 2),
            "std_delta": round(statistics.stdev(adj_deltas), 2) if len(adj_deltas) > 1 else 0,
            "min_delta": min(adj_deltas),
            "max_delta": max(adj_deltas),
            "uniform_delta_ratio": round(
                sum(1 for d in adj_deltas if d <= 2) / len(adj_deltas), 4
            ),  # fraction of adjacent pairs with very similar length
        }

    # Paragraph burstiness CV
    para_cv = paragraph_burstiness_cv(paras)
    cv_values = [p["cv"] for p in para_cv]
    para_cv_stats = {}
    if cv_values:
        para_cv_stats = {
            "mean_cv": round(statistics.mean(cv_values), 4),
            "min_cv": round(min(cv_values), 4),
            "max_cv": round(max(cv_values), 4),
            "low_cv_paragraphs": sum(1 for c in cv_values if c < 0.3),
        }

    # Hedge density
    hedge_per_100 = hedge_density(prose, total_words)

    # Lexical TTR
    ttr = lexical_ttr(wlist)

    # N-gram repetition (trigram)
    tri_gram_rep = ngram_repetition(wlist, n=3)
    bi_gram_rep = ngram_repetition(wlist, n=2)

    # Semicolon / colon density
    semi_per_1000, colon_per_1000 = semicolon_colon_density(prose, total_words)

    # Paragraph-ending restatement
    restatements = paragraph_ending_restatement(paras)

    # Transition phrase density
    transition_count = sum(
        1 for phrase in TRANSITION_PHRASES if phrase in prose.lower()
    )

    return {
        "total_words": total_words,
        "total_sentences": len(sents),
        "total_paragraphs": len(paras),
        "adjacent_sentence_delta": adj_stats,
        "paragraph_burstiness_cv": para_cv_stats,
        "paragraph_cv_details": para_cv,
        "hedge_density_per_100_words": hedge_per_100,
        "lexical_ttr": ttr,
        "bigram_repetition": bi_gram_rep,
        "trigram_repetition": tri_gram_rep,
        "semicolons_per_1000_words": semi_per_1000,
        "mid_sentence_colons_per_1000_words": colon_per_1000,
        "paragraph_ending_restatements": restatements,
        "transition_phrase_count": transition_count,
    }


def main():
    ap = argparse.ArgumentParser(
        description="Stylometric diagnostics for human-article-writer"
    )
    ap.add_argument("file", help="Markdown file to analyze (or '-' for stdin)")
    ap.add_argument("--json", action="store_true",
                    help="Output results as JSON")
    args = ap.parse_args()

    try:
        text = sys.stdin.read() if args.file == "-" else \
            pathlib.Path(args.file).read_text(encoding="utf-8")
    except (FileNotFoundError, PermissionError, IsADirectoryError,
            UnicodeDecodeError, OSError) as exc:
        print(f"Error reading {args.file}: {exc}", file=sys.stderr)
        sys.exit(2)

    result = analyze(text)

    if args.json:
        print(json_mod.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"=== Stylometric diagnostics: {args.file} ===")
        print(f"Words: {result['total_words']} | "
              f"Sentences: {result['total_sentences']} | "
              f"Paragraphs: {result['total_paragraphs']}")
        print()

        adj = result["adjacent_sentence_delta"]
        if adj:
            print("Adjacent sentence rhythm delta (Δ_adj):")
            print(f"  Mean delta: {adj['mean_delta']} words")
            print(f"  Std delta:  {adj['std_delta']} words")
            print(f"  Min/Max:    {adj['min_delta']} / {adj['max_delta']}")
            print(f"  Uniform ratio (<=2 words): {adj['uniform_delta_ratio']}")
            print("    -> Human: varied deltas | AI: uniform deltas")
            print()

        pcv = result["paragraph_burstiness_cv"]
        if pcv:
            print("Paragraph burstiness CV:")
            print(f"  Mean CV: {pcv['mean_cv']}")
            print(f"  Min/Max: {pcv['min_cv']} / {pcv['max_cv']}")
            print(f"  Low-CV paragraphs (<0.3): {pcv['low_cv_paragraphs']}")
            print("    -> Human: higher CV | AI: uniform sentence lengths")
            print()

        print(f"Hedge density: {result['hedge_density_per_100_words']} per 100 words")
        print(f"Lexical TTR:   {result['lexical_ttr']}")
        print(f"Bigram repetition:  {result['bigram_repetition']}")
        print(f"Trigram repetition: {result['trigram_repetition']}")
        print("    -> Human: lower repetition | AI: higher repetition")
        print()

        print(f"Semicolons per 1000 words:   {result['semicolons_per_1000_words']}")
        print(f"Mid-sentence colons per 1000: {result['mid_sentence_colons_per_1000_words']}")
        print("    -> AI tends to overuse semicolons and mid-sentence colons")
        print()

        if result["paragraph_ending_restatements"]:
            print("Paragraph-ending topic restatements (suspected AI summarization):")
            for r in result["paragraph_ending_restatements"]:
                print(f"  Paragraph {r['paragraph']}: Jaccard={r['jaccard']}")
        else:
            print("Paragraph-ending restatements: none detected")
        print()

        print(f"Transition/announcing phrases: {result['transition_phrase_count']}")
        print("    -> High count suggests formulaic structure")

    sys.exit(0)


if __name__ == "__main__":
    main()
