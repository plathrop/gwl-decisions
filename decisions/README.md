# decisions

**A protocol for decision records: what deserves one, how a record changes
after it is accepted, and how to keep a corpus of them honest.**

Decision records (also called ADRs) fail in a specific way. Not by being
missing — by being *wrong later*: an accepted record quietly rewritten to
describe what the code does now, a superseded record still claiming to be
current, a decision re-made because nobody found the record from two years
ago. Each of those costs a reader the one thing a record is for, which is
knowing what was decided and why.

This skill encodes a lifecycle and a format that are checkable, plus the
tooling to check them. It is opinionated on purpose: records are for decisions
somebody ratifies, and one signature is enough — a one-maintainer repository
ratifies with its own.

## What is here

| Path                                             | What it is                                                                                                                                                               |
| ------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| [`SKILL.md`](SKILL.md)                           | The runtime protocol: artifact taxonomy, when a record is earned, anatomy, lifecycle, amend/supersede procedures, reading order, agent obligations, adoption.            |
| [`references/writing.md`](references/writing.md) | Depth for drafting: worked good/bad examples per section, how to write a summary line and a rubric record, how to write an amendment justification.                      |
| [`assets/template`](assets/template)             | What `drs.py new` copies. Deliberately extensionless: a markdown formatter would rewrite its `{{placeholder}}` substitutions and `new` would silently stop substituting. |
| [`scripts/drs.py`](scripts/drs.py)               | `new`, `index`, `check`. Python 3.11+, standard library only.                                                                                                            |
| [`VERSION`](VERSION)                             | The release this copy came from. Read by `drs.py --version`; asserted against the tag by the upstream repository's CI.                                                   |

The test suite lives outside the skill, at [`../tests`](../tests), so the
installed artifact carries no tests.

## Setup

Install it from a release, and run the tool **from inside the repository whose
records you are touching** — whichever mode you installed it in. The records
directory is discovered from the working directory, not from the script:

```bash
cd /path/to/your/repo
python3 ~/.agents/skills/decisions/scripts/drs.py new "Publish writes durably"
python3 ~/.agents/skills/decisions/scripts/drs.py index
python3 ~/.agents/skills/decisions/scripts/drs.py check
```

The default records directory is `<repo root>/docs/decisions`, found by walking
up from the current directory to the nearest `.git`; `--dir` overrides it and
may go before or after the subcommand.

Run the tool you installed: the extraction of a release, unaltered. Committing
that extraction into the adopting repository is supported and is called
*vendored*; a copy you edit is a fork, which is yours to maintain and is not
this protocol. Do not invoke one checkout's tool against another checkout's
records — `drs.py --version` is how you say which one you ran, and a tool
pointed at a corpus it did not come from cannot say what it was checked against.

`new` reads the author from `git config user.name` unless you pass `--author`;
reviewers are passed with repeated `--reviewer` flags, because a scaffold
cannot know who will ratify it.

A fresh scaffold reports exactly two errors — an empty `summary` and an empty
`reviewers` — and that is the design, not a broken scaffold. Both are things
the scaffold cannot know: the summary is the author's judgement, and the
ratifier's name belongs to the ratifier, who adds it in the pull request.

Run the tests from the repository root with:

```bash
python3 -m unittest discover -s tests
bash tests/roundtrip.sh   # needs dprint; proves the formatter and the tool agree
```

## The shape it enforces

Front matter in a deliberately small YAML subset — flat scalars, one nested
`status` mapping, sequences of scalars in any shape a formatter emits (flow,
wrapped flow with a trailing comma, or block) — with states `Draft`, `Accepted`,
`Amended`, `Deprecated`, `Superseded`, and a body of five sections plus
`### Do Nothing`.

Two rules do most of the work:

- **Bodies are not rewritten to change what was decided.** A compatible change
  is amended in place, anchored to a record that says which clause moved;
  a reversal is superseded. The test is semantic: *would someone applying the
  record now make a different choice?*
- **The index is generated, committed, and checked.** It is the answer to
  "have we already decided this?", and a stale one is an error.

## What `check` cannot do

It verifies structure: ids, states, edges, headings, links, index freshness,
duplicate-looking titles. It cannot tell you whether the reasoning is honest,
whether an amendment was really compatible, whether every clause of a split
record landed in exactly one successor, or whether the alternatives were
considered rather than reconstructed afterwards. A clean `check` means the
corpus is internally consistent, not that it is good. `SKILL.md` says so in as
many words, and it should stay that way.

## Adoption

Forward-only by default: new records follow the format, and existing ones are
left alone until someone touches them. Unmanaged files — `.md` files in the
records directory with no front matter — are warnings, and errors under
`--strict`, which promotes tolerated findings to errors (unmanaged files, junk
metadata, and `--ref` id collisions) and leaves adoption exemptions and
duplicate-title warnings alone, because those cannot be fixed mechanically and
in the first case must not be fixed at all.

For a full migration, retrofit in place: add front matter, keep the bodies,
keep the original decision dates, mint ids in chronological order, and record
the adoption in one record carrying `legacy_bodies` — the enumerated ids whose
bodies predate the section format. That list demotes their heading and
filename findings to `legacy` exemptions (reported separately from warnings,
grouped by deviation shape unless `--verbose` is passed), so a migrated corpus
can pass `check` without rewriting the bodies the protocol forbids rewriting.

Do not copy decisions forward, and do not move old records into an archive
directory: `Deprecated` and `Superseded` already say a record is historical,
and moving it breaks every inbound reference from specs, code comments, and
instructions that are often immutable by convention.
