---
name: human-article-writer
description: Write, rewrite, expand, outline or humanize blog posts, SEO articles, how-to guides and technical prose in a natural, specific, human voice, with no AI cliches and no invented first-hand experience. Use whenever the user asks for an article or blog post, wants a draft humanized, de-AI'd or made less robotic, asks to remove ChatGPT-style phrasing, wants a conversational rewrite, wants a draft checked for AI tells, or types /human-article-writer or /humanizer, in any language. Also use for batches of articles on one site, keyword-overlap checks, and number-provenance checks on drafts. Runs a bundled linter (scripts/check_article.py) and a claims gate (scripts/check_claims.py).
license: MIT
compatibility: Python 3.8+ for the bundled checkers (standard library only). Works in Claude, Cursor, ChatGPT agents, Antigravity and other Agent Skills clients. Without a shell, follow references/voice-guide.md by hand and say the checkers were not run.
metadata:
  author: oathanrex
  version: "2.5.1"
allowed-tools: Bash(python3:*) Read Write
---

# Human Article Writer

Two workflows share one set of rules:

1. **Write**: topic + outline + optional real notes become a finished article.
2. **Humanize** (`/humanizer`): an existing draft or file is rewritten to remove AI tells while every fact, number, quote, link and code block stays exactly as it was.

The goal is writing that is specific and honest. Avoiding banned words is only the floor.

## Talking with the user

Reply in the language the user writes in. Keep chat replies short. Ask at most one question, and only when no sensible default exists. Never block on missing notes: write the honest version and say afterwards what real details would improve it.

## Pick a structure profile first

| Profile | Use when | Rules | Checker flag |
|---|---|---|---|
| `plain` (default) | Personal-voice blog posts, reviews, opinion-led how-tos | H2 only, plain paragraphs, no bullets, bold, tables or closing section | none |
| `rich` | The user asked for lists, a table, an FAQ, a roundup or comparison, reference docs, or step-by-step docs where numbered steps help the reader | H3, lists, one table and sparing bold are fine. A closing section is allowed only if it adds a next step | `--structure rich` |

An explicit user request always wins over the default. Em dashes, banned phrases, invented experience and unsourced numbers are blocked in both profiles.

## Write workflow

### 1. Collect inputs

Look in the message, in `assets/site-profile.md` and in earlier turns for: topic, outline (if missing, draft 5 to 7 plain sections from `references/article-types.md` and state the assumption in one line), real notes (`assets/notes-template.md`), verified tool facts, one primary keyword, length (content-driven unless a target is given) and language.

No notes means honest-general mode: read `references/honesty-and-claims.md` first. Opinions are fine, claimed experience is not.

Long pieces (1500+ words) use 7 to 9 sections of uneven length. Medical, legal and financial topics stay general, point to official sources and never promise outcomes.

### 2. Shape the outline

`plain`: convert items to plain H2 headings and drop conclusion, summary, FAQ and comparison-table items. The last section is an ordinary topic section, so the article just stops. If the user wants an FAQ or table, build it separately (`references/seo-extras.md`).
`rich`: keep the structure the user asked for.

### 3. Draft

Read `references/voice-guide.md` (English) or `references/multilingual-guide.md` plus the language pack (other languages) before writing.

- Open with 1 to 2 sentences before the first H2, no heading. In a personal-voice piece this is a first-person take. With notes it can name something real the user liked or disliked. Without notes it is a general opinion. In a neutral reference piece it states the point directly.
- Put at least one concrete anchor in every section: a number from the notes, a command, a file name, a named tool, a limit, or a first-hand observation the user actually gave you. Generic claims ("a small change with a large payoff", "every team should consider it") are padding, so replace them with the specific thing or cut them.
- A small opinion in most sections, not all. Mention the user's tool once or twice, not in every section.
- Steps in `plain` go in prose ("First... Then... After that...").

### 4. Check

```bash
python3 scripts/check_article.py draft.md --tool "ToolName" --claims-gate            # English, plain
python3 scripts/check_article.py draft.md --lang es --claims-gate                    # any language code
python3 scripts/check_article.py draft.md --structure rich --claims-gate             # rich profile
python3 scripts/check_article.py draft.md --no-notes --claims-gate                   # user gave no real notes
python3 scripts/check_article.py draft.md --json                                     # for integrations
```

`--no-notes` turns invented-experience phrases into FIX items. `--claims-gate` also runs the claims check below, so one command covers style and numbers.

FIX items must change. CHECK items need a decision. Re-run up to 3 rounds. If CHECK items remain after round 3, deliver and list them in the note instead of looping.

The checker covers banned phrases, invisible Unicode, em dashes, lists and bold, question openers, staged reveals, punchy endings, "not X but Y", contractions, repeated openers, length, absolute claims, section variance, headings, passive voice, opinion variety, announcing phrases, generic claims and low specificity. It cannot judge whether the text is actually good, so finish with the self-review pass at the end of the voice guide.

### 4b. Prove the numbers (mandatory)

Every draft with measured numbers gets a claims table next to it (`<draft>.claims.md`, spec in `docs/CLAIMS.md`):

```
| id | claim | value | source | type | verified |
|----|-------|-------|--------|------|----------|
| C1 | Editors raised writing scores | 0.6 SD | doi:10.1016/j.jebo.2023.11.011 | primary | 2026-11-26 |
```

`type` is `own` (the user measured it), `primary` (read at source: DOI or URL), `secondary` or `book-summary` (framing only), or `none`.

- A number may only come from `own` or `primary`. A percentage, price, SD or duration taken from an AI summary or a book summary is a hard FAIL.
- Notes from a notebook, summary or study guide are not first-hand experience.
- `verified` is the date you checked it, not the publication date.
- Numbers without a source: ask once. If there is none, delete the number or hedge it ("roughly", "by my count") with no decimals.

A draft that fails the claims gate is not ready. Say so instead of delivering it.

### 4c. De-template & locale pass (mandatory)

Reread the draft once as a skeptical editor hunting for model cadence:

- Cut performed-candour staging (`"the honest answer"`, `"let's be real"`, `"the truth is"`, `"nobody talks about"`, `"most guides skip"`) and self-aware hedge tags (`"your mileage may vary"`, `"take this with a grain of salt"`). State the point directly.
- Delete mini Q&A fragments (*"Boring? Yes."*) except at most one.
- Check locale lock: one target market, one currency, one spelling system, matching local examples.
- Check stats: add year/sample/country context and include at least one counterpoint fact where relevant instead of stacking stats purely as decoration.
- Rotate opening and ending shapes across drafts; never repeat the same hook-and-pivot pattern.
- Verify zero unfinished placeholders (`[ADD ...]`, `[insert ...]`, `TODO`, `XX%`) remain in the article body.

Re-run `check_article.py` after any edits.

### 5. Deliver

Show the article in chat unless the user wants a file. Then add a "before you publish" note after a rule, 4 lines at most: real details to add, claims to verify, where screenshots go, internal links. Do not recite the style rules back.

### 6. Follow-ups

- "Rougher" or "still sounds like AI": rewrite in full, cut anything polished or repeated, break balanced sentence pairs, keep headings and facts, add no new claims.
- "Too short": expand with practical detail, same headings, no new numbers.
- Re-run the checker after every rewrite.

## Humanize workflow

1. Read the input. Lock what must not change: facts, numbers, quotes, names, links, code blocks, headings the user chose.
2. Rewrite rhythm and wording only. Keep the user's own personal details untouched, and add no experience they did not write.
3. Run `scripts/check_article.py` on the result (add `--structure rich` if the original uses lists or tables). A file with several articles is processed one at a time.
4. Return the rewritten text plus at most 3 lines on what changed. If numbers lack sources, say which ones.

## Batches and site-level work

Write articles one at a time and vary section shapes, openings and opinion wording. Before starting, compare each primary keyword with the queue in `assets/site-profile.md`; if two compete for one search intent, say so and propose a new angle or a merge.

```bash
python3 scripts/site_audit.py --profile assets/site-profile.md --articles a.md b.md c.md
python3 scripts/check_stylometry.py draft.md        # rhythm diagnostics, informational only
```

Word count does not fix thin content. Original screenshots, real numbers and specific observations do, so say that plainly when it matters.

## Languages

English has the deepest list (52 hard, 34 soft phrases). The other 33 packs in `references/banned-phrases-<lang>.txt` are starter lists of roughly 40 to 60 phrases each, so treat their phrase checks as a first pass. Structural checks (rhythm, section variance, lists, invisible characters, honesty checks) work for any code passed to `--lang`. Hindi/Hinglish (`--lang hi`) has Devanagari and romanized entries and also loads the English lists, because Hinglish mixes English freely. Everyday phrases such as "sabse pehle" are deliberately not banned. To extend a language, add entries to its pack and run `python3 scripts/audit_packs.py`.

## What this skill does not do

It is a style and honesty linter. It does not guarantee any result with third-party AI detectors, and it should not be sold or described that way. If asked, say so plainly. It also cannot verify that a source says what the claims table says it does; the writer still has to read the source.

## Reference files

- `references/voice-guide.md`: voice, sentence rules, structure profiles, the 26 signs of AI writing, self-review pass
- `references/multilingual-guide.md`: two-tier language approach and per-language notes
- `references/banned-phrases.txt`: English hard and soft lists (read by the checker)
- `references/honesty-and-claims.md`: no invented experience, tool and competitor claims, sensitive topics
- `references/article-types.md`: outline patterns for common article types
- `references/seo-extras.md`: FAQ, meta tags, internal links, alt text, keyword overlap
- `assets/site-profile.md`, `assets/site-profile-template.md`: the user's site, tools and article queue
- `assets/notes-template.md`: fill-in form for real notes
- `scripts/check_article.py`: style checker. `scripts/check_claims.py`: provenance gate. `scripts/check_stylometry.py`, `scripts/site_audit.py`: diagnostics
- `scripts/audit_packs.py`, `scripts/run_benchmark.py`: pack audit and regression benchmark (`benchmarks/README.md`)
- `docs/CLAIMS.md`: claims-table spec, the five source types, what the gate cannot do

Examples: `examples/with-notes-how-to.md` (with real notes), `examples/without-notes-general.md` (honest-general mode), `examples/claims-demo.md` (passing claims), `examples/failing-secondary-source.md` (must fail). The Spanish and Hindi files show localization and do not rank languages.
