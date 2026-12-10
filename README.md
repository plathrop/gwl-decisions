# gwl-decisions

**A protocol for decision records: what deserves one, how a record changes
after it is accepted, and how to keep a corpus of them honest.**

This repository ships one skill — [`decisions/`](decisions/) — together with the
checker that keeps a corpus honest and the records this repository keeps about
itself. It exists as its own repository because a protocol with adopters needs
what a monorepo of skills cannot give it: releases an adopter can pin, a
changelog that says what changed semantically, and a compatibility corpus that
fails when the format moves.

> **Status: pre-release.** There is no tag yet, so there is nothing to pin.
> The scaffolding is being assembled in private; see [Releases](#releases).

## What is here

| Path                                 | What it is                                                                        |
| ------------------------------------ | --------------------------------------------------------------------------------- |
| [`decisions/`](decisions/)           | **The skill.** This is the artifact an adopter installs, and nothing else here.   |
| [`docs/decisions/`](docs/decisions/) | This repository's own records. They govern this repository, not its adopters.     |
| [`EVIDENCE.md`](EVIDENCE.md)         | Measurements and incidents, kept as written; records cite it rather than restate. |
| [`CHANGELOG.md`](CHANGELOG.md)       | What each release changed for an adopter.                                         |
| [`tests/`](tests/)                   | The tool's suite. Deliberately outside the skill: the artifact ships no tests.    |

Two directories are called "decisions", and they are different things:

- **`decisions/`** is the skill — you *install* it, then run its tool from
  inside whatever repository you are editing.
- **`docs/decisions/`** is a record corpus — you *read* it, and its index is
  [`docs/decisions/README.md`](docs/decisions/README.md).

Keeping the corpus at the path the protocol defaults to is deliberate: this
repository runs the same thing every adopter runs.

## Install

The artifact is a directory containing `SKILL.md`. Put it wherever your harness
looks for skills — `.agents/skills/` is the portable location:

```bash
git clone --branch <tag> https://github.com/plathrop/gwl-decisions /tmp/gwl-decisions
mkdir -p ~/.agents/skills
cp -r /tmp/gwl-decisions/decisions ~/.agents/skills/decisions
```

Many harnesses also accept their own skills directory (for example
`~/.pi/agent/skills/`), and a symlink from a checkout works if you are working
on the skill itself. There is no package, no build, and no installation step
beyond placing the directory: the artifact is the file tree at the tag.

## Use

Run the installed tool from inside the repository whose records you are
touching — the records directory is discovered from the working directory:

```bash
python3 ~/.agents/skills/decisions/scripts/drs.py new "Publish writes durably"
python3 ~/.agents/skills/decisions/scripts/drs.py index
python3 ~/.agents/skills/decisions/scripts/drs.py check --strict
```

`drs.py --version` prints two lines: the release this copy came from, and a
hash of its normative surface. See [Releases](#releases).

## Releases

Tags are dates — `2026-12-10`, with a trailing letter for a second release in
one day (`2026-12-10a`) — and they are annotated, signed, and immutable. A tag
never moves, and a tag ruleset enforces that rather than promising it. The
signature is checked with `git verify-tag` against
[`.github/allowed_signers`](.github/allowed_signers), so anyone can verify it
without the forge; it is checked before the tag is pushed, because a pushed tag
is immutable and a mistake in one cannot be fixed.

Adopters pin the **tag**. The identity hash exists for the other direction: an
installed copy cannot know which tag it was cloned from, so `--version` and the
`check` summary line say which rules it is running, and each release note ends
with the hash it was cut at. The rule for what the hash covers is one sentence:
*everything whose change could change whether an existing record passes `check`*.

## Why a skill and not a package

Three things are easy to conflate, and only one of them belongs in this
repository's shape:

- the **artifact** — a directory with `SKILL.md`, portable across harnesses;
- the **transport** — a clone, a copy, a symlink, or a harness's package
  installer, any of which can wrap the artifact later;
- the **identity** — a tag to pin, and an identity hash to recognise.

Harness packaging is transport, and adopting one before the artifact needed it
would have let a single harness's discovery rules decide this repository's
layout. If a package ever earns a place here it will be a thin adapter over the
same directory, and removing it will cost nothing.

## Records in this repository

The protocol binds this repository as well as its adopters: `docs/decisions/`
holds the decisions, [`EVIDENCE.md`](EVIDENCE.md) holds the evidence they cite,
and `CHANGELOG.md` holds what each release changed. The boundary between those
three, and between them and the normative `SKILL.md`, is itself a record
([DR-0002](docs/decisions/0002-where-the-reasoning-lives.md)).

## License

[MIT](LICENSE).
