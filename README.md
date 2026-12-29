<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.svg">
  <img src="docs/assets/banner-light.svg" alt="The words LIBER PRIMUS drawn in runes, above the line: 12,956 runes, still unread" width="100%">
</picture>

# Cicada 3301: the Liber Primus

[![CI](https://github.com/Dukotah/cicada3301/actions/workflows/ci.yml/badge.svg)](https://github.com/Dukotah/cicada3301/actions/workflows/ci.yml)

In 2014 the anonymous group Cicada 3301 released a book written in runes. Part of it has been solved. **Pages 0–54, all
12,956 runes, have not.** This repository is an open attempt to read them: code that reproduces every known solved page,
a record of everything tried so far, and a set of challenges anyone can take on.

**[Try a challenge](CHALLENGES.md)** · **[See what's been ruled out](liber-primus/MEASURED-CEILING.md)** · **[Read the paper](PAPER.md)** · **[Discuss](https://github.com/Dukotah/cicada3301/discussions)** · **[AI agents start here](AGENTS.md)**

## Where it stands

<!-- Keep this section short. When a round is filed: update the date, round and row count here, and put the full note
     at the top of docs/HISTORY.md. check_consistency.py and challenges/c27_repo_shape.py check these numbers. -->

**Still unsolved.** Current through Round 51 (2026-12-22).

- **The text looks almost perfectly random.** The one clear exception is that the same rune rarely appears twice in a row:
  about 0.66% of the time, where chance gives 3.45%.
- **That makes it "OTP-class".** Either the key was a truly random pad, which no computer can recover, or it was derived
  from a short seed, which could be found by search. The text alone can't tell us which.
- **A recent finding that held up:** the printed word lengths look like English words counted in Latin letters, not in
  runes. ([Round 50](liber-primus/analysis/round50/PAPER.md), re-tested in [Round 51](liber-primus/analysis/round51/PAPER.md))

Every attempt is logged in `LEDGER.json` (472 rows), with what it covered and how it was checked.

## Find your way

| I want to… | Go to |
|---|---|
| Learn what Cicada 3301 is | [Overview](research/00-overview.md), then the [puzzles](puzzles/) |
| Check the offline archive and acquisition evidence | [Audit status](research/STATUS.md); [M06 path-count correction](research/integrity/ACQUISITION-EVIDENCE.md); [M07 saved capture-index witnesses](research/integrity/CDX.md); [M08 target-register hash/path evidence](research/integrity/TARGETS.md) |
| Check rights before reusing corpus material | [Corpus licensing notice](corpus/LICENSES.md), including verified terms and explicitly unknown rights |
| Read the pages that are solved | [`SOLVED-PAGES.json`](liber-primus/SOLVED-PAGES.json) |
| Know what has been ruled out, and how firmly | [Measured ceiling](liber-primus/MEASURED-CEILING.md) |
| Check whether an idea has been tried | [`LEDGER.json`](liber-primus/LEDGER.json) or the [elimination ledger](liber-primus/ELIMINATION-LEDGER.md) |
| Attack it myself | [Solver's dossier](liber-primus/SOLVERS-DOSSIER.md) |
| Pick up the current work | [Pickup notes](liber-primus/PICKUP-HERE.md) and [open lanes](docs/OPEN-LANES.md) |
| Run a whole research round | [Armada roadmap](docs/ARMADA-ROADMAP.md): the next ten rounds, pre-aimed, open for claim |
| Know who made it | [Identity theories](identity/). Nobody knows, and this repo doesn't claim to. |

## Try it

```bash
git clone https://github.com/Dukotah/cicada3301
cd cicada3301/liber-primus
pip install -e .

python tests/validate.py           # reproduce every known solved page
python lp_try.py --key DIVINITY    # test your own key against the pages
```

Think you've solved it? [`verify_solution.py`](liber-primus/verify_solution.py) judges a key against rules fixed in
advance. Run it with `--selftest` first to watch it accept a good key and reject a bad one.

## Take on a challenge

There are 37 bounded challenges, from a one-hour fix to a whole pre-aimed research round (C28–C37). Most come with a script that tells you when you're done.
13 challenges have been crossed so far, and everyone who crosses one goes in the
[hall of fame](CHALLENGES.md#hall-of-fame).

Other ways to help: [contribute a result or correction](CONTRIBUTING.md), or
[donate computer time](liber-primus/volunteer/).

## Before you trust a "no"

Three lessons this project learned the hard way:

1. **Prove your tool works first.** Plant a known message and recover it. Otherwise "found nothing" means nothing.
2. **Allow for skipped key letters.** Because repeats are suppressed, a rigid decoder scores even the *correct* key as noise.
3. **Raise the bar as you search more.** Try enough keys and the best wrong one starts to look good.

Older negatives here were tested only against English plaintext. The [paper](PAPER.md) explains how that was found and
what it changed.

<details>
<summary><b>Check this repo's claims yourself</b></summary>

<br>

Run these from the repository root. If any of them fails, don't trust the rest.

```bash
python3 liber-primus/tests/validate.py                     # reproduces every known solve
python3 liber-primus/verify_solution.py --selftest         # accepts a good key, rejects a bad one
python3 -m pytest liber-primus/benchmark/ -q               # the tools recover planted messages
python3 liber-primus/analysis/handoff/validate_ledger.py   # must report 0 unsound negatives
```

</details>

<details>
<summary><b>What's in each folder</b></summary>

<br>

| Folder | What's there |
|---|---|
| [`liber-primus/`](liber-primus/) | The cryptanalysis: core library, data, tests and every round of [analysis](liber-primus/analysis/README.md) |
| [`challenges/`](challenges/) | Checker scripts and example solutions |
| [`puzzles/`](puzzles/) | The 2012, 2013 and 2014 puzzles, step by step |
| [`research/`](research/) | Background reports with sources, plus early [dead ends](research/DEAD_ENDS.md) |
| [`ciphers/`](ciphers/) | The ciphers and hiding techniques 3301 used |
| [`identity/`](identity/) | Theories about who made it, weighed against evidence |
| [`corpus/`](corpus/) | Collected primary and community material |
| [`sources/`](sources/) | Source list and provenance |
| [`docs/`](docs/) | The website, open lanes and [other public ledgers](docs/CROSS-LEDGER.md) |
| [`archive/`](archive/) | Old branches, kept for the record |

</details>

<details>
<summary><b>Project history and past corrections</b></summary>

<br>

This project has corrected its own headline more than once, and keeps the old versions. The full round-by-round record,
including what was retracted and why, is in [`docs/HISTORY.md`](docs/HISTORY.md).

</details>
