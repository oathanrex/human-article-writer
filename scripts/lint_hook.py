#!/usr/bin/env python3
"""
lint_hook.py - keep the bundled examples clean (pre-commit and CI entry point).

check_article.py takes one file, but pre-commit passes many. This runs it per file, with the
flags each example needs (language, notes mode, claims gate). Claims sidecars and the two
claims demo articles are skipped, because check_claims.py covers them.

Usage:
    python scripts/lint_hook.py examples/*.md
"""
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent

EXAMPLE_FLAGS = {
    "with-notes-how-to.md": ["--tool", "ExampleTool", "--claims-gate"],
    "without-notes-general.md": ["--no-notes"],
    "multilingual-spanish-edition.md": ["--lang", "es"],
    "hindi-article.md": ["--lang", "hi"],
}
SKIP = ("claims-demo.md", "failing-secondary-source.md")


def main(argv):
    failed = 0
    for name in argv:
        art = pathlib.Path(name)
        if art.suffix != ".md" or art.name.endswith(".claims.md") or art.name in SKIP:
            continue
        flags = EXAMPLE_FLAGS.get(art.name, [])
        res = subprocess.run([sys.executable, str(HERE / "check_article.py"), str(art), *flags],
                             capture_output=True, text=True)
        if res.returncode != 0:
            failed += 1
            print(f"--- {art}")
            print(res.stdout.rstrip() or res.stderr.rstrip())
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
