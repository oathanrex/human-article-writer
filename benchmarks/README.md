# Benchmark

`python scripts/run_benchmark.py` runs the checker over `benchmarks/fixtures/` and writes `results.json`.
`python scripts/run_benchmark.py --check` exits 1 if the core corpus regresses, and CI runs it.

## What this is, and what it is not

The fixtures are **hand-written** short articles. This is a regression corpus for the checker in this repo. It does
not measure GPTZero, Turnitin, Originality or any other third-party detector, and no number here should be quoted
as a detection or evasion rate. The "human" folder holds plain human-style writing samples written for this repo, not
scraped web text.

Because the author of the corpus also wrote the checker, a perfect score on the core set shows the rules are
internally consistent, nothing more. To make that less cosy, the corpus includes an adversarial set.

## Categories

| Folder | Count | Expected result |
|---|---|---|
| `human` | 8 | passes (no FIX items) |
| `skill_assisted` | 8 | passes |
| `raw_llm` | 8 | flagged (at least one FIX item) |
| `adversarial` | 7 | stretch set, reported separately |

Core metrics treat `raw_llm` as the positive class and `human` + `skill_assisted` as the negative class.
Precision is TP / (TP + FP). Recall is TP / (TP + FN).

## Adversarial set

`adv-01` to `adv-05` are AI-flavoured, list-free and free of banned phrases. The classic FIX rules miss all of them,
and the `generic claim` and `low specificity` checks catch them. `adv-06` and `adv-07` are known misses on purpose:
bland prose in which almost every sentence contains a proper noun or a number. They stay in the corpus so the
reported adversarial recall (5 of 7 at the time of writing) is not inflated. If you improve the checker and the
number goes up, the test `test_adversarial_set_reports_known_misses_honestly` reminds you to add harder samples.

## Adding a sample

Drop a `.md` file in the matching folder, run `python scripts/run_benchmark.py`, and commit the updated
`results.json` (a test fails if it is stale).
