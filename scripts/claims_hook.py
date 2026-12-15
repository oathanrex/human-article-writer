#!/usr/bin/env python3
"""
claims_hook.py - pre-commit entry point for the provenance gate.

pre-commit passes the changed article files. For each article that has an
<article>.claims.md sidecar, run check_claims.py. Articles without a sidecar are
skipped here (use `check_article.py --claims-gate` to make a sidecar mandatory).
Sidecar files themselves are ignored.

Usage:
    python scripts/claims_hook.py examples/claims-demo.md ...
"""
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent


def main(argv):
    failed = 0
    for name in argv:
        art = pathlib.Path(name)
        if art.suffix != ".md" or art.name.endswith(".claims.md"):
            continue
        sidecar = art.with_name(art.stem + ".claims.md")
        if not sidecar.exists():
            continue
        res = subprocess.run(
            [sys.executable, str(HERE / "check_claims.py"), "--article", str(art), "--claims", str(sidecar)],
            capture_output=True, text=True,
        )
        if res.returncode != 0:
            failed += 1
            print(res.stdout.rstrip())
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
