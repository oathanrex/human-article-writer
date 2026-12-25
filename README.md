# human-article-writer

An AI writing skill and CLI linter that produces blog posts and technical guides in an authentic, conversational voice. It removes robotic AI phrasing, pushes for specific detail instead of generic filler, and blocks fabricated experience claims and unsourced numbers. English has the deepest checks, 33 more languages have starter phrase packs, and the structural checks work for any language code.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Tested on Python 3.10-3.13](https://img.shields.io/badge/python-3.10--3.13-blue.svg)](https://www.python.org/downloads/)
[![CI](https://github.com/oathanrex/human-article-writer/actions/workflows/ci.yml/badge.svg)](https://github.com/oathanrex/human-article-writer/actions/workflows/ci.yml)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

---

## Why this exists

Most AI-generated articles sound identical. They open with throat-clearing clichés (*"In today's fast-paced world"*), overuse em dashes, balance every point into neat lists of three, and wrap up with a redundant "Conclusion" section. Worse, when asked to write reviews or tutorials, language models routinely invent fake benchmarks, phantom test runs, and unverifiable privacy claims.

Readers spot the formula immediately. Search engines discount repetitive, unoriginal text.

This repository gives AI coding assistants (Antigravity, Claude, ChatGPT, Cursor) a rigorous framework to write like an experienced practitioner sharing practical notes with a peer. It pairs style rules with an automated Python linter that catches AI patterns before anything gets published.

---

## What makes it different

1. **Honesty-first.** With real notes, the skill uses your exact numbers and observations. Without notes it switches to honest-general mode and forbids claimed first-hand experience.
2. **Provenance gate.** `check_claims.py` refuses any number whose source is an AI summary, a book summary or a newsletter. Style lint asks *does this read like a human*; the gate asks *could a human have written it*. `check_article.py --claims-gate` runs both in one command.
3. **Specificity, not just banned words.** Besides phrase lists, the checker flags generic filler ("every team should consider it") and articles where almost no sentence contains a number, command, file, name or first-hand observation.
4. **Two structure profiles.** `plain` (default) is paragraphs only, for personal-voice posts. `--structure rich` allows lists, tables, H3 and a closing section for docs, roundups and guides, while still blocking banned phrases, em dashes and invented experience.
5. **Zero dependencies.** Standard-library Python only, 119 `unittest` tests, a pack audit and a regression benchmark, all enforced in CI.
6. **Honest about its limits.** It is a style and honesty linter. It does not promise anything about third-party AI detectors, and the benchmark says exactly what it does and does not measure.

### How it compares to prompt-only humanizer skills

| Capability | Prompt-only humanizer skills | `human-article-writer` |
|---|---|---|
| **Enforcement** | Relies on LLM following `SKILL.md` instructions | **Skill + deterministic Python CLI** (`check_article.py`, `lint_hook.py`, pre-commit + CI) |
| **Language coverage** | Typically English-only | **34 live language packs** (including Hindi/Hinglish, Arabic, Bengali, Spanish, etc.) |
| **Number & source verification** | None (prose style rewrite only) | **Claims provenance gate** (`check_claims.py` blocks uncited numbers & secondary sources) |
| **Specificity & stylometry** | Manual / qualitative review | **`check_stylometry.py`** + concrete-detail density & structure mode checks (`plain` vs `rich`) |
| **SEO / site health** | None | **`site_audit.py`** (cannibalization & structural similarity checks) |
| **Regression safety** | No prose benchmark gate | **119 `unittest` tests** + **31-sample benchmark gate** (Core F1 `1.0`, FP `0.0`) |

---

## Quick example

### Standard AI output (typical prompt)
> *"In today's fast-paced DevOps environment, container build performance is crucial for seamless developer velocity. In this section, let us explore Docker layer caching. Furthermore, it is important to remember that BuildKit revolutionizes workflow efficiency. In conclusion..."*

### Output with human-article-writer
> *"Waiting six minutes for a one-line code change to build inside a container gets old fast. Most of that time usually goes to cache misses on dependencies that did not even change. Once you reorder the Dockerfile instructions to keep package installs above source files, build times drop under thirty seconds on local machines."*

---

## Project structure

```
human-article-writer/
├── SKILL.md                          # Core agent skill instructions and workflow
├── README.md                         # Project documentation
├── LICENSE                           # MIT License
├── pyproject.toml                    # Packaging (pip install .) and CLI entry points
├── .pre-commit-config.yaml           # flake8 (real errors), example lint, claims gate, pack audit
├── CONTRIBUTING.md                   # Contribution guide
├── CHANGELOG.md                      # Release notes
│
├── .github/
│   └── workflows/
│       └── ci.yml                    # Tests (Python 3.10–3.13), examples, claims, packs, benchmark, packaging
│
├── docs/
│   └── CLAIMS.md                     # Claims-table spec: five source types, four rules
│
├── tests/                            # Automated test suite (zero-dependency, 119 tests)
│   ├── test_checker.py               # Unit & CLI tests for the style checker
│   ├── test_claims.py                # Unit & CLI tests for the provenance gate
│   ├── test_stylometry.py            # Tokenization and stylometry tests
│   ├── test_site_audit.py            # Site audit tests
│   ├── test_v25.py                   # Structure modes, claims gate, specificity, packs, benchmark, versions
│   └── test_hindi.py                 # Hindi/Hinglish: Indic phrase matching, pack, English base
│
├── references/                       # Style standards and linguistic datasets
│   ├── voice-guide.md                # Sentence cadence, rhythm, and tone
│   ├── multilingual-guide.md         # Two-tier multi-language architecture guide
│   ├── honesty-and-claims.md         # First-hand experience verification rules
│   ├── article-types.md              # Structural outlines for 5 common article types
│   ├── seo-extras.md                 # FAQs, meta tags, and internal link specs
│   └── banned-phrases*.txt           # Phrase packs: English (deepest) + 33 starter packs
│
├── assets/                           # Project templates
│   ├── site-profile.md               # Example profile for technical developer tools
│   ├── site-profile-template.md      # Blank profile template for any niche
│   └── notes-template.md             # Scratchpad for real testing data
│
├── scripts/                          # Automated linting tools
│   ├── __init__.py                   # Makes scripts a Python package
│   ├── check_article.py              # Zero-dependency markdown style linter
│   ├── check_claims.py               # Number provenance gate (every number needs a receipt)
│   ├── check_stylometry.py           # Stylometric diagnostics (Δ_adj, CV, TTR, n-gram)
│   ├── claims_hook.py                # pre-commit entry point for the provenance gate
│   ├── lint_hook.py                  # Lints the bundled examples with the right flags (pre-commit and CI)
│   ├── audit_packs.py                # Fails if a language pack is dead, thin or has duplicates
│   ├── run_benchmark.py              # Regression benchmark (--check for CI)
│   └── site_audit.py                 # Site cannibalization & structural similarity audit
│
├── agents/
│   └── openai.yaml                   # OpenAI agent skills config
│
├── benchmarks/                       # Hand-written regression corpus (31 samples)
│   ├── README.md                     # What the numbers mean and what they do not
│   ├── results.json                  # Latest run
│   └── fixtures/
│       ├── human/
│       ├── raw_llm/
│       ├── skill_assisted/
│       └── adversarial/              # Includes known misses on purpose
│
└── examples/                         # Verified reference articles
    ├── with-notes-how-to.md          # Mode 1: Technical tutorial with real test data
    ├── with-notes-how-to.claims.md   # Claims sidecar for with-notes-how-to.md
    ├── without-notes-general.md      # Mode 2: General overview with zero fake claims
    ├── claims-demo.md                # Claims-demo article (passes both checkers)
    ├── claims-demo.claims.md         # Claims sidecar for claims-demo.md
    ├── failing-secondary-source.md   # Must-fail example (book-summary numbers)
    ├── failing-secondary-source.claims.md
    ├── multilingual-spanish-edition.md # Representative localized sample (Latin script)
    └── hindi-article.md              # Representative localized sample (Devanagari script)
```

The Spanish and Hindi articles are illustrative samples chosen to show localized writing across different scripts. They are not an exhaustive list or a statement of language preference; the supported language packs are listed below, and one article per language is not required.

---

## Getting started

### 1. Install the skill
Copy this repository folder into your agent skills directory (for example `.claude/skills/human-article-writer/`, `.gemini/antigravity-ide/builtin/skills/` or your project `.agents/skills/`). The folder must contain `SKILL.md`, `scripts/`, `references/` and `assets/`.

Optional, for the command line anywhere: `pip install .` adds `human-article-writer` (the style checker), `haw-claims` and `haw-benchmark`.

### 2. Configure your site profile (optional)
Fill in `assets/site-profile.md` with your site name, domain, and tool specifics. When defined, the skill automatically aligns with your technical domain.

### 3. Generate an article
Give your agent a topic and optional test notes:

```markdown
TOPIC: Speeding up local Docker builds
OUTLINE:
- Why builds slow down
- Cache invalidation gotchas
- Practical Dockerfile fixes
NOTES:
- Tested with BuildKit on Ubuntu 24.04
- Reordering COPY commands cut build time from 2m 40s to 18s
```

The agent writes the draft, executes `scripts/check_article.py`, resolves flagged patterns, and presents the clean article.

---

## Running the linter manually

Tested on Python 3.10–3.13 with no third-party dependencies:

```bash
# Standard check (content-driven length, no rigid word quota)
python scripts/check_article.py draft.md --tool "MyTool"

# Style check and number provenance in one command (needs draft.claims.md when the draft has measured numbers)
python scripts/check_article.py draft.md --claims-gate

# Docs, roundups and guides where lists, tables and H3 are wanted
python scripts/check_article.py draft.md --structure rich

# No real notes were given: claimed experience becomes a hard failure
python scripts/check_article.py draft.md --no-notes --strict

# Other languages
python scripts/check_article.py draft.md --lang es

# Machine-readable output
python scripts/check_article.py draft.md --json
python scripts/check_article.py draft.md --sarif > results.sarif
```

### CLI options

| Flag | Default | Description |
|---|---|---|
| `--target INT` | `0` (content-driven) | Target word count. When `> 0`, enforces `--tolerance`. |
| `--tolerance FLOAT` | `0.15` | Allowed variance when `--target` is set |
| `--tool STR` | none | Product name, to check self-promotion frequency |
| `--max-tool INT` | `3` | Maximum tool mentions |
| `--no-notes` | off | Claimed first-hand experience becomes a FIX |
| `--lang CODE` | `en` | Language code (any code works; 34 have phrase packs) |
| `--structure plain\|rich` | `plain` | `rich` allows lists, bold, tables, H3 and a closing section |
| `--claims-gate` | off | Also run `check_claims.py` on `<article>.claims.md` |
| `--strict` | off | Exit 1 on CHECK items as well as FIX |
| `--json` / `--sarif` | off | Structured output |
| `--version` | | Print the version |

Exit codes: `0` clean, `1` FIX found (or CHECK in `--strict`), `2` unreadable file or bad arguments.

---

## Linter checks

The checker classifies findings into three tiers:

- **FIX (Hard Failures)**:
  - Banned AI vocabulary and throat-clearing intros
  - Em dashes (`—`) and spaced hyphens (` -- `)
  - In `plain` mode: bulleted or numbered lists, bold text and Markdown tables
  - Question-based opening sentences (*"Have you ever wondered...?"*)
  - Redundant conclusion sections (*"In summary"*, *"Final thoughts"*, *"Fazit"*, *"Kesimpulan"*)
  - One-line dramatic closers (*"Let that sink in"*, *"Read that again"*, *"That is the real win"*)
  - Experience claims made without input notes (in `--no-notes` mode)

- **CHECK (Quality Warnings)**:
  - Corporate filler words (*"utilize"*, *"comprehensive"*, *"navigate"*, *"robust"*)
  - Generic claims (*"every team should consider it"*, *"a small change with a large payoff"*)
  - Low specificity: fewer than a quarter of sentences carry a number, command, file, proper name or first-hand observation
  - Absolute privacy or security guarantees (*"100% safe"*, *"zero risk"*)
  - Sentence length monotony (average sentence length > 17 words or < 25% short sentences)
  - Shallow -ing participle riders (*", ensuring seamless workflows"*, *", highlighting the importance"*)
  - Vague connection copulas (*"serves as a"*, *"acts as a"*, *"stands as a testament"*)
  - Arguing with phantom objections (*"I'm not saying"*, *"Don't get me wrong"*, *"A tempting approach would be"*)
  - Document meta-talk (*"In this article we explore"*, *"This section discusses"*)
  - Section heading echoed in opening sentence
  - Robotic transition announcements (*"Let us now discuss"*, *"Moving on to"*)
  - Clickbait heading phrasing
  - Symmetrical section word counts (uniform length across sections)
  - Unvarying opinion markers (repeating the same opinion prefix repeatedly)

- **INFO (Context Verifications)**:
  - Inventory of specific numbers and metrics for author verification against original testing logs

---

## Supported languages

The linter and writing engine operate on a **two-tier architecture**:

### Tier 1: 34 phrase packs

English is the deepest list (45 hard-banned and 34 soft phrases). The other 33 are starter lists of roughly 40 to 60 AI cliches each, so treat their phrase checks as a first pass and extend them for your own use. Packs: `ar`, `bn`, `cs`, `da`, `de`, `el`, `en`, `es`, `fa`, `fi`, `fr`, `he`, `hi`, `hu`, `id`, `it`, `ja`, `ko`, `ms`, `nl`, `no`, `pl`, `pt`, `ro`, `ru`, `sv`, `sw`, `th`, `tl`, `tr`, `uk`, `ur`, `vi`, `zh`.

Two pack formats are supported: sectioned (`[hard]` / `[soft]`) and pipe lines (`robotic phrase | natural alternative`, all treated as hard). `python scripts/audit_packs.py` fails on a dead, thin or duplicate-ridden pack, and CI runs it.

### Tier 2: Universal Extensible Architecture (100+ Additional Languages)
For any other language supported by modern LLMs or Google Translate (e.g. Marathi, Tamil, Telugu, Estonian, Latvian, Lithuanian, Slovak, etc.):
1. Pass the language code: `python scripts/check_article.py draft.md --lang <code>`
2. All language-agnostic checks execute universally: sentence cadence, section length symmetry variance, code-fence isolation, heading depth, list-of-three, burstiness distribution, and honesty enforcement.
3. Custom vocabulary packs can be dropped into `references/banned-phrases-<code>.txt` and are auto-discovered immediately.

---

## Automated testing

```bash
python -m unittest discover tests      # 119 tests
python scripts/audit_packs.py          # every language pack is live
python scripts/run_benchmark.py --check
```

GitHub Actions (`.github/workflows/ci.yml`) runs the suite on Python 3.10–3.13, lints the bundled examples, runs both claims examples (one must pass, one must fail), audits the packs, runs the benchmark gate, flake8 for real errors, and installs the built wheel in a clean environment to run the CLI.

### Benchmark

`benchmarks/` holds 31 hand-written samples (human, skill-assisted, raw LLM, adversarial). It is a regression corpus for this checker, not a measurement of any third-party AI detector. The core set scores precision 1.0 and recall 1.0, which shows the rules are consistent with each other. The adversarial set is the honest number: 5 of 7 samples are caught, and two are known misses kept on purpose. Details in [benchmarks/README.md](benchmarks/README.md).

---

## Two operating modes

The repository includes tested reference articles calibrated to pass all default linter rules cleanly:

- [examples/with-notes-how-to.md](examples/with-notes-how-to.md): Mode 1 (Real Notes, 900 words). Shows how authentic benchmark numbers, setup quirks, and concrete trade-offs are presented without corporate marketing language.
- [examples/without-notes-general.md](examples/without-notes-general.md): Mode 2 (Honest General, 900 words). Demonstrates how to explain concepts and architectural patterns thoroughly when the author has not conducted personal hands-on tests, avoiding fabricated personal anecdotes.
- [examples/multilingual-spanish-edition.md](examples/multilingual-spanish-edition.md): Representative Latin-script sample demonstrating Tier 1 native phrase checks and localized conversational tone.
- [examples/hindi-article.md](examples/hindi-article.md): Representative Devanagari-script sample demonstrating Unicode support, danda cadence, and localized opinion markers.

These two localized articles are examples of the shared multilingual workflow, not the only languages the project supports or prioritizes. The checker and language packs cover the language codes listed in [Supported languages](#supported-languages); examples are selective demonstrations, not a per-language checklist.

---

## Contributing

Contributions of new language phrase packs, regex refinements, and additional edge-case tests are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) for details on submitting pull requests.

## License

Released under the [MIT License](LICENSE).
