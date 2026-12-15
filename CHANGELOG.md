# Changelog

All notable changes to this project are documented in this file.

## [2.5.1] - 2026-12-08

### Fixed
- **Devanagari (and other Indic) phrases silently never matched.** `phrase_regex()` wrapped every phrase in `\b`, but Python's `\w` does not match combining marks, so any phrase ending in an anusvara or vowel sign ("इस लेख में", "आइए जानते हैं", "यह कहना गलत नहीं होगा") was dead. Phrases in Devanagari through Sinhala now use explicit lookarounds. Bengali and the other Indic packs benefit too.
- **`--lang hi` ignored the English lists** although the pack header said they were loaded as a base. Hindi/Hinglish now merges the English hard and soft lists (`BASE_EN_LANGS`). Other languages are unchanged.
- **Everyday Hinglish was a hard FIX.** "sabse pehle" is no longer banned, and "ant mein", "aakhir mein", "beshak", "koi shak nahi" moved from hard to soft, so natural writing is not blocked.
- **Precomposed and decomposed nukta forms (ज़ vs ज + ़) now match each other**: phrases and lines are NFC-normalized before matching.

### Changed
- **Hindi pack rewritten**: 57 hard and 42 soft entries (was 22 and 16), covering the Devanagari AI openers and templates the old pack missed ("आज के डिजिटल युग में", "यह कहना गलत नहीं होगा", "सफलता की कुंजी", "महत्वपूर्ण भूमिका निभाता है" and similar) next to the romanized forms.

### Added
- `tests/test_hindi.py`: 18 tests for the fixes above. The suite is 119 tests.

### Not changed
- The three-item-list check (`THREE_LIST`) still uses `\w{3,15}` and does not see Devanagari words that contain combining marks. Known limitation.

## [2.5.0] - 2026-12-08

### Fixed
- **19 of 34 language packs were dead.** Packs written as `phrase | alternative` lines (bn, cs, da, el, fa, fi, he, hu, id, ms, no, ro, sv, sw, th, tl, uk, ur, vi) had no `[hard]` header, and the loader silently dropped every line. They now load, and `scripts/audit_packs.py` plus a CI job make sure a pack can never go dead again.
- **Benchmark scored raw LLM text as "passed".** `run_benchmark.py` discarded the checker's output whenever it exited 1 (which it does on any FIX item) and fell back to a default. It now parses stdout for exit codes 0 and 1 and treats anything else as an error, never as a verdict. Precision and recall used the same formula; they are now computed separately.
- **False positives on ordinary words.** `unlock`, `navigate`, `landscape`, `journey`, `overall` and `robust` are legitimate in technical writing ("biometric unlock", "navigate to Settings"). They moved from hard failures to CHECK items, and the AI-specific phrases built on them ("unlock the power", "ever-evolving landscape", "embark on a journey") stay hard.
- **Oversized de/fr/zh packs flagged normal idioms** ("dans la lune", "faire d'une pierre deux coups") and common words ("pleinement"). Trimmed to AI tells only, with the real tells restored ("pierre angulaire", "catalyseur", "Eckpfeiler", "Katalysator", "抓手", "打法", and similar).
- **Pre-commit claims hook never worked** (it looked for `X.claims.claims.md`). Replaced by `scripts/claims_hook.py`.
- **Three CLI flags did nothing** (`--voice-profile`, `--domain`, `--claims-gate`). The first two are removed. `--claims-gate` is now implemented.
- **`pip install .` produced a CLI with no phrase lists.** The `references/` packs now ship as a sibling package, and CI installs the wheel and runs the entry point.
- SARIF output carried a hard-coded version. It now reads `__version__`, and a test keeps SKILL.md, pyproject, `scripts/__init__.py`, the checker and this file in sync.
- `SKILL.md` frontmatter now follows the Agent Skills shape (string `compatibility`, string `allowed-tools`, flat `metadata`), and a test enforces it. The duplicate lowercase `skill.md` under `.agents/` is gone.

### Added
- **`--structure rich`.** Plain mode stays the default. Rich mode allows lists, bold, tables, H3 and a closing section when the user asked for them, while banned phrases, em dashes, invisible characters and invented experience stay blocked.
- **`--claims-gate`.** One command runs the style check and the provenance check, and a missing sidecar is a FIX when the article contains measured numbers.
- **Specificity checks (English).** `generic claim` flags filler such as "every team should consider it" and "a small change with a large payoff". `low specificity` flags articles where fewer than a quarter of sentences carry a number, command, file, proper name or first-hand observation. These are CHECK items.
- **`scripts/audit_packs.py`**, **`scripts/claims_hook.py`**, **`scripts/lint_hook.py`**, `--version`, and a `[project.scripts]` entry point.
- **Benchmark corpus of 31 samples** (8 human, 8 raw LLM, 8 skill-assisted, 7 adversarial), a regression gate (`--check`), and honest reporting: the adversarial set includes samples the checker is known to miss, and the results file says so. See `benchmarks/README.md`.
- **`tests/test_v25.py`**: 41 tests covering all of the above. The suite is 101 tests.
- Python 3.8 to 3.13 in CI (vermin confirms the code needs 3.7).

### Changed
- `SKILL.md` rewritten: structure profiles (plain and rich), concrete-anchor rule, one combined check command, a bounded 3-round loop, a Humanize workflow, an honest Languages section, and an explicit "what this skill does not do". The description is now written to trigger reliably.
- README no longer calls the non-English packs "curated native" lists. English is the deepest (45 hard, 34 soft); the rest are starter lists.
- pre-commit runs flake8 for real errors only and drops black, which the codebase was never formatted with.
- Added `check_claims.py` provenance gate, `docs/CLAIMS.md`, the two claims examples and `tests/test_claims.py` (previously listed as Unreleased).

## [2.4.1] - 2026-11-23

### Fixed
- **Sentence splitter no longer breaks on abbreviations**: `Dr. Smith`, `Mr. Jones`, `e.g. that`, `etc.`, and similar abbreviation periods were being treated as sentence boundaries, corrupting the average sentence length, passive-voice ratio, short-sentence ratio, and repeated-opener detection. Abbreviation periods are now protected before splitting and restored after.
- **Removed redundant "I think" double-flagging**: A repeated `I think` was reported twice (once by the opinion-variety check and once by a separate English-only block). The redundant block is removed; the opinion-variety check reports it once.

### Added
- **Regression tests**: `test_sentences_split_abbreviations` (unit) and `test_no_double_flag_for_repeated_opinion` (integration) lock in both fixes. Test suite is now 19 tests.
- **CI workflow**: `.github/workflows/ci.yml` runs the test suite across Python 3.10 to 3.13 on every push and pull request, plus a job that lints all bundled examples to keep them passing clean.

## [2.4.0] - 2026-10-18

### Added
- **Automated Test Suite**: Zero-dependency `tests/test_checker.py` containing 16 unit and CLI integration tests using Python's standard `unittest` library.
- **Two-Tier Language Architecture Documentation**: Clarified Tier 1 (34 Curated Native Language Packs with dedicated phrase dictionaries and regexes) vs. Tier 2 (Universal Extensible Engine for 100+ Additional Languages) across `README.md`, `SKILL.md`, and `multilingual-guide.md`.

- **Content-Driven Adaptive Length**: Replaced rigid default 900-word quota with content-driven adaptive length evaluation (evaluates substantive technical depth and per-section coverage without forcing artificial word padding; optional `--target <N>` remains available for client briefs).
- **Bundled Reference Examples Calibrated**: Re-calibrated `examples/with-notes-how-to.md` (897 words) and `examples/without-notes-general.md` (842 words) to pass all checks cleanly out-of-the-box.
- **Checker Tokenization**: Enhanced Unicode word tokenization to properly include Devanagari combining marks (`\u0900-\u097F`).
- **Contributing Guidelines**: Added automated test execution commands to `CONTRIBUTING.md`.

## [2.2.0] - 2026-10-17

### Added
- **Universal Multi-Language Support**: Extensible architecture supporting all 100+ languages from Google Translate and modern LLMs.
- **Native Language Packs**: Added built-in banned phrase and pattern packs for Spanish (`es`), French (`fr`), German (`de`), Portuguese (`pt`), and Italian (`it`).
- **Side-by-Side Multilingual Showcase**: Demonstrating anti-AI human cadence across English, Spanish, French, and German in `references/multilingual-guide.md`.

### Improved
- Checker: Added Portuguese and Italian opinion & experience patterns.
- Fully neutralized all regional and niche references across entire codebase.

## [2.1.0] - 2026-10-17

### Added
- **Dynamic Language Auto-Discovery**: Checker dynamically detects and loads language packs (`banned-phrases-<lang>.txt`) from the references directory.
- **Unicode-Aware Tokenization**: Full regex support for accented characters, umlauts, cedillas, Devanagari, and non-Latin scripts.
- **Universal Developer & Tech Examples**: Authentic, realistic software engineering guides (Docker build optimization, credential management).

### Improved
- Checker: Multilingual opinion & experience detection patterns for major world languages.
- Checker: Multilingual conclusion heading and transition phrase checks.
- References: Cleaned up niche references in `honesty-and-claims.md` and `seo-extras.md`.

### Fixed
- Fixed bug where `check_opinion_variety` was hardcoded to English opinions even when `--lang` was set to another language.
- Fixed `choices=["en", "hi"]` restriction in `check_article.py` to allow dynamic language codes.
- Fixed unused `import math` and moved `from collections import Counter` to module level.

## [2.0.0] - 2026-10-17

### Added
- **Multi-language support**: Multilingual banned phrases and checker support
- **Example articles**: Complete examples (with notes, without notes, multilingual)
- **Enhanced checker**: Section length variance, heading quality, passive voice, opinion variety, transition phrases
- **JSON output**: `--json` flag for programmatic integration
- **Blank site profile template**: `assets/site-profile-template.md` for any niche
- **Contributing guide**: `CONTRIBUTING.md`
- **MIT License**
- **Professional README** with installation, usage, and SEO keywords

## [1.0.0] - 2026-10-17

### Initial Release
- Core SKILL.md with 6-step workflow
- Voice guide with anti-AI-detection patterns
- Banned phrases list (hard + soft)
- Honesty and claims framework
- Article types reference (5 types)
- SEO extras reference
- Site profile with article queue
- Notes template
- Python checker script
