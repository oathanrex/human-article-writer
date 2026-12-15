#!/usr/bin/env python3
"""
run_benchmark.py - regression benchmark for the human-article-writer checker.

The corpus in benchmarks/fixtures/ is hand-written, not scraped. It measures how the
CHECKER behaves on four kinds of text. It does not measure any third-party AI detector.

  human            plain human-style posts      -> must PASS  (no FIX items)
  skill_assisted   output written with the skill -> must PASS
  raw_llm          typical unprompted LLM prose  -> must be FLAGGED (at least one FIX item)
  adversarial      AI-flavoured prose with no banned phrases (stretch set, reported separately;
                   some samples are known misses on purpose, see benchmarks/README.md)

Classifier view: "flagged" means the checker reported at least one FIX item.
Positives are raw_llm. Negatives are human + skill_assisted.

Usage:
    python scripts/run_benchmark.py [--corpus benchmarks] [--output benchmarks/results.json] [--check]

--check exits 1 when the core corpus regresses (a negative gets flagged, or a raw_llm sample passes).
"""
import argparse
import json as json_mod
import pathlib
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = pathlib.Path(__file__).resolve().parent
CORE_POSITIVE = ["raw_llm"]
CORE_NEGATIVE = ["human", "skill_assisted"]
STRETCH = ["adversarial"]
SPECIFICITY_MARKERS = ("low specificity", "generic claim")


def _run_json(script, article_path):
    """Run a script with --json. Parse stdout whatever the exit code (check_article exits 1 on FIX)."""
    try:
        res = subprocess.run(
            [sys.executable, str(HERE / script), str(article_path), "--json"],
            capture_output=True, text=True, timeout=60,
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        return None, f"{script} failed to run: {exc}"
    if res.returncode not in (0, 1):
        return None, f"{script} exited {res.returncode}: {res.stderr.strip()[:200]}"
    try:
        return json_mod.loads(res.stdout), None
    except json_mod.JSONDecodeError:
        return None, f"{script} produced no JSON"


def run_checker(article_path):
    data, err = _run_json("check_article.py", article_path)
    if data is None:
        # a crash is an error, never a verdict
        return {"error": err, "fix": [], "check": [], "info": [], "passed": None, "stats": {}}
    return data


def run_stylometry(article_path):
    data, _ = _run_json("check_stylometry.py", article_path)
    return data or {}


def analyze_category(category_path):
    out = []
    for article_path in sorted(category_path.glob("*.md")):
        out.append({
            "file": article_path.name,
            "checker": run_checker(article_path),
            "stylometry": run_stylometry(article_path),
        })
    return out


def _flagged(item):
    return item["checker"].get("passed") is False


def _flagged_with_specificity(item):
    chk = item["checker"]
    if chk.get("passed") is False:
        return True
    return any(any(m in c for m in SPECIFICITY_MARKERS) for c in chk.get("check", []))


def _ratio(num, den):
    return round(num / den, 3) if den else None


def compute_metrics(categories):
    pos = [it for c in CORE_POSITIVE for it in categories.get(c, [])]
    neg = [it for c in CORE_NEGATIVE for it in categories.get(c, [])]
    errors = [it["file"] for items in categories.values() for it in items if it["checker"].get("passed") is None]

    tp = sum(1 for it in pos if _flagged(it))
    fn = len(pos) - tp
    fp = sum(1 for it in neg if _flagged(it))
    tn = len(neg) - fp

    precision = _ratio(tp, tp + fp)
    recall = _ratio(tp, tp + fn)
    f1 = None
    if precision is not None and recall is not None and (precision + recall) > 0:
        f1 = round(2 * precision * recall / (precision + recall), 3)

    skill = categories.get("skill_assisted", [])
    raw = categories.get("raw_llm", [])
    skill_pass = _ratio(sum(1 for it in skill if not _flagged(it)), len(skill))
    raw_pass = _ratio(sum(1 for it in raw if not _flagged(it)), len(raw))

    adv = [it for c in STRETCH for it in categories.get(c, [])]
    adv_fix = sum(1 for it in adv if _flagged(it))
    adv_spec = sum(1 for it in adv if _flagged_with_specificity(it))

    misclassified = (
        [f"raw_llm/{it['file']} passed (missed)" for it in categories.get("raw_llm", []) if not _flagged(it)]
        + [f"{c}/{it['file']} flagged (false positive)" for c in CORE_NEGATIVE
           for it in categories.get(c, []) if _flagged(it)]
    )
    return {
        "counts": {c: len(v) for c, v in categories.items()},
        "true_positives": tp, "false_negatives": fn, "false_positives": fp, "true_negatives": tn,
        "precision": precision, "recall": recall, "f1": f1,
        "false_positive_rate": _ratio(fp, fp + tn),
        "skill_assisted_pass_rate": skill_pass,
        "raw_llm_pass_rate": raw_pass,
        "skill_improvement_over_raw": None if skill_pass is None or raw_pass is None else round(skill_pass - raw_pass, 3),
        "adversarial_total": len(adv),
        "adversarial_flagged_by_fix": adv_fix,
        "adversarial_flagged_incl_specificity": adv_spec,
        "adversarial_recall_fix_only": _ratio(adv_fix, len(adv)),
        "adversarial_recall_with_specificity": _ratio(adv_spec, len(adv)),
        "errors": errors,
        "misclassified": misclassified,
    }


def main():
    ap = argparse.ArgumentParser(description="Run the human-article-writer regression benchmark")
    ap.add_argument("--corpus", default="benchmarks", help="Corpus directory (contains fixtures/)")
    ap.add_argument("--output", default="benchmarks/results.json", help="Where to write results JSON")
    ap.add_argument("--check", action="store_true", help="Exit 1 if the core corpus regresses")
    args = ap.parse_args()

    corpus_path = pathlib.Path(args.corpus)
    fixtures_path = corpus_path / "fixtures"
    if not fixtures_path.is_dir():
        print(f"Error: fixtures not found: {fixtures_path}", file=sys.stderr)
        sys.exit(2)

    categories = {}
    for cat_dir in sorted(fixtures_path.iterdir()):
        if cat_dir.is_dir():
            categories[cat_dir.name] = analyze_category(cat_dir)

    metrics = compute_metrics(categories)
    output = {
        "note": "Hand-written regression corpus. Measures this checker only, not third-party AI detectors.",
        "metrics": metrics,
        "categories": categories,
    }
    out_path = pathlib.Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json_mod.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    m = metrics
    print("=== Benchmark (checker regression corpus) ===")
    print(f"Samples: {m['counts']}")
    print(f"Core:  precision {m['precision']}  recall {m['recall']}  F1 {m['f1']}  false-positive rate {m['false_positive_rate']}")
    print(f"       raw_llm pass rate {m['raw_llm_pass_rate']}  skill_assisted pass rate {m['skill_assisted_pass_rate']}  improvement {m['skill_improvement_over_raw']}")
    print(f"Stretch (adversarial, {m['adversarial_total']} samples): recall {m['adversarial_recall_fix_only']} with FIX only, "
          f"{m['adversarial_recall_with_specificity']} when specificity checks count")
    if m["misclassified"]:
        print("Misclassified:", *m["misclassified"], sep="\n  - ")
    if m["errors"]:
        print("Errors:", *m["errors"], sep="\n  - ")
    print(f"\nResults written to {out_path}")

    if args.check and (m["misclassified"] or m["errors"]):
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
