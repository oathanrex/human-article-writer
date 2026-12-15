#!/usr/bin/env python3
"""
audit_packs.py - sanity-check every banned-phrase pack in references/.

Fails (exit 1) when a pack is dead (loads zero phrases), too thin, has duplicates,
or has an entry that would match almost anything (1 character, or only punctuation).

Usage:
    python scripts/audit_packs.py [--min 20] [--json]
"""
import argparse
import json as json_mod
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_article  # noqa: E402

REFS = HERE.parent / "references"
SOFT_HEADER = re.compile(r"^\[soft\]\s*$", re.M)
HARD_HEADER = re.compile(r"^\[hard\]\s*$", re.M)


def audit(min_phrases=20):
    report, errors = {}, []
    for lang in check_article.get_available_languages():
        path = REFS / ("banned-phrases.txt" if lang == "en" else f"banned-phrases-{lang}.txt")
        raw = path.read_text(encoding="utf-8")
        hard, soft = check_article.load_phrases(lang)
        entries = [norm for norm in hard + soft]
        dupes = sorted({e for e in entries if entries.count(e) > 1})
        tiny = [e for e in entries if len(e.strip()) < 2 or not re.search(r"\w", e)]
        sectioned = bool(HARD_HEADER.search(raw) and SOFT_HEADER.search(raw))
        piped = any("|" in ln for ln in raw.splitlines() if ln.strip() and not ln.lstrip().startswith("#"))
        info = {"hard": len(hard), "soft": len(soft), "duplicates": dupes, "too_short_entries": tiny,
                "format": "sectioned" if sectioned else ("pipe" if piped else "unknown")}
        report[lang] = info
        if not hard and not soft:
            errors.append(f"{lang}: pack is dead (0 phrases loaded)")
        elif len(entries) < min_phrases:
            errors.append(f"{lang}: only {len(entries)} phrases, minimum is {min_phrases}")
        if info["format"] == "unknown":
            errors.append(f"{lang}: neither [hard]/[soft] sections nor 'phrase | alternative' lines found")
        if dupes:
            errors.append(f"{lang}: duplicate entries: {', '.join(dupes[:5])}")
        if tiny:
            errors.append(f"{lang}: entries too short to be safe: {tiny[:5]}")
    return report, errors


def main():
    ap = argparse.ArgumentParser(description="Audit language packs")
    ap.add_argument("--min", type=int, default=20, help="Minimum phrases per pack (default 20)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    report, errors = audit(a.min)
    if a.json:
        print(json_mod.dumps({"packs": report, "errors": errors}, indent=2, ensure_ascii=False))
    else:
        print(f"Audited {len(report)} packs")
        for lang, i in sorted(report.items()):
            print(f"  {lang:3s} {i['format']:9s} hard={i['hard']:3d} soft={i['soft']:3d}")
        print("OK, all packs live" if not errors else "\n".join(["ERRORS:"] + [f"  - {e}" for e in errors]))
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
