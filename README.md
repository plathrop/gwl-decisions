# gwl-decisions

**A protocol for decision records: what deserves one, how a record changes
after it is accepted, and how to keep a corpus of them honest.**

This repository ships one skill — [`decisions/`](decisions/) — together with the
checker that keeps a corpus honest and the records this repository keeps about
itself. It exists as its own repository because a protocol with adopters needs
what a monorepo of skills cannot give it: releases an adopter can pin, a
changelog that says what changed semantically, and a compatibility corpus that
fails when the format moves.

> **Status: released.** Every release carries one asset, `decisions-<tag>.tar.gz`.
> The two tags from 2026-12-10 predate that and publish no file; they are
> documented as deprecated below. See [Releases](#releases).

## What is here

| Path                                 | What it is                                                                        |
| ------------------------------------ | --------------------------------------------------------------------------------- |
| [`decisions/`](decisions/)           | **The skill.** This is the artifact an adopter installs, and nothing else here.   |
| [`docs/decisions/`](docs/decisions/) | This repository's own records. They govern this repository, not its adopters.     |
| [`EVIDENCE.md`](EVIDENCE.md)         | Measurements and incidents, kept as written; records cite it rather than restate. |
| [`CHANGELOG.md`](CHANGELOG.md)       | What each release changed for an adopter.                                         |
| [`tests/`](tests/)                   | The tool's suite. Deliberately outside the skill: the artifact ships no tests.    |
| [`scripts/`](scripts/)               | Repository tooling: the release procedure, wrapped by `mise run release:*`.       |

Two directories are called "decisions", and they are different things:

- **`decisions/`** is the skill — you *install* it, then run its tool from
  inside whatever repository you are editing.
- **`docs/decisions/`** is a record corpus — you *read* it, and its index is
  [`docs/decisions/README.md`](docs/decisions/README.md).

Keeping the corpus at the path the protocol defaults to is deliberate: this
repository runs the same thing every adopter runs.

## Install

Start from a release asset. `decisions-<tag>.tar.gz` is the `decisions/` tree as
it stands at that tag, and nothing else from this repository.

**Fetched** — take the asset wherever you need it and run the tool from there:

```bash
gh release download <tag> --repo plathrop/gwl-decisions \
    --pattern 'decisions-*.tar.gz' --pattern SHA256SUMS
sha256sum -c SHA256SUMS
mkdir -p ~/.agents/skills
tar -xzf "decisions-<tag>.tar.gz" -C ~/.agents/skills
```

**Vendored** — unpack the same asset into a repository and commit it, in
whichever directory that repository installs skills to:

```bash
gh release download <tag> --repo plathrop/gwl-decisions \
    --pattern 'decisions-*.tar.gz' --pattern SHA256SUMS
sha256sum -c SHA256SUMS
mkdir -p .agents/skills && tar -xzf "decisions-<tag>.tar.gz" -C .agents/skills
git add .agents/skills/decisions
```

`--repo` matters: run without it inside an adopting repository and `gh` looks
for the release in *that* repository.

Vendored is what an adopter chooses when a check must survive the network being
unavailable, which is what rebuild-from-description needs. Upgrade either mode
by replacing the directory whole; never edit inside it.

Extract to *wherever your harness looks for skills* — `.agents/skills/` is the
portable location, and most harnesses also read their own directory
(`~/.pi/agent/skills/`, `.pi/skills/`, `.claude/skills/`). This repository does
not name one, deliberately: transport is not the artifact, and a single
harness's discovery rules must not decide the shape of a protocol meant for all
of them (DR-0003).

What is supported is a release. A copy you edit is a fork: yours to keep, yours
to maintain, and not this protocol.

### Checking what you installed

```bash
sha256sum -c SHA256SUMS                                   # it is the published file
gh attestation verify "decisions-<tag>.tar.gz" --repo plathrop/gwl-decisions
python3 ~/.agents/skills/decisions/scripts/drs.py --version  # drs <tag>, identity <hash>
```

The checksum and the attestation say the file is the one that was published. To
check that it is the *tree* at the tag, and not merely a file somebody uploaded,
re-derive the tree from the tag and compare — this runs from a clone of
`gwl-decisions`, not from the installed copy:

```bash
git clone https://github.com/plathrop/gwl-decisions /tmp/gwl-decisions
python3 /tmp/gwl-decisions/scripts/release.py verify-asset <tag> "decisions-<tag>.tar.gz"
```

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
one day (`2026-12-10a`). They are annotated and immutable, and the commit a
release tag points at came through `main` signed.

The second half does not follow from the first. A tag ref does not inherit the
branch ruleset, so it can point at any commit, including one that never went
through `main`. So a release requires that **the tagged commit came through
`main`**: it is signed by a key in
[`.github/allowed_signers`](.github/allowed_signers) and it is an ancestor of
`main`. The procedure asserts both before the tag is pushed — the only moment a
mistake can still be fixed — and the release job asserts the same things
afterwards, by running the same code. Tag objects are signed as well, as a
practice rather than a requirement: the release rests on the commit signature and
the frozen ref, and the tag signature is what a forge shows as verified.
`release:verify` reports a missing one and does not refuse it.

A release publishes the tag **and one rendering of it**: a `decisions-<tag>.tar.gz`
asset, a `SHA256SUMS` beside it, and a build provenance attestation. The tag
remains the authority — the asset is re-derivable from it, and
`release:verify-asset` proves a given file is that tree — so the asset carries
no trust of its own. It exists because an adopter who cannot clone otherwise has
nothing to install.

Release immutability is enabled on this repository, so a published asset and its
tag cannot be modified or deleted. A mistake is repaired by another release,
never by re-cutting one.

**Support window:** the last thirty days of releases, and never fewer than the
last three regardless of age. Older releases remain fetchable — a tag is
immutable and its asset with it — they are simply not supported.

**Deprecated releases:** `2026-12-10` and `2026-12-10a` predate release assets.
Both are valid tags: annotated, a signed commit, on `main`. Neither publishes a
file, neither carries an attestation, and release immutability was enabled after
them — what protects them is the tag ruleset. Use them only if you have a
reason; every later release is the better choice.

### Cutting a release

Four commands, each of which refuses rather than guesses and says why:

```bash
mise run release:prepare 2026-12-10     # set VERSION, open a CHANGELOG section
#   ... write the entry, which ends with the identity hash, then commit and
#   land it on main
mise run release:preflight              # everything that must be true first
mise run release:tag "the headline"     # annotated tag; the message is the headline
mise run release:push                   # push, then confirm what origin has
```

Pushing the tag is what publishes. The `Release` workflow verifies the tag
again, renders the asset, attests its provenance, creates the release as a
draft, attaches the files, publishes it, and finally runs the adopter's path
against what it just published — download, checksum, extract, run, compare with
the tag. A re-run refuses rather than modifying a release that exists.

`mise run release:build 2026-12-10` renders the asset locally, into `dist/`,
without publishing anything. It is the same code the workflow runs, so a release
can be inspected before a tag is cut.

`release:preflight` is the one that matters. It refuses on a dirty tree, off
`main`, a `HEAD` that is not `origin/main`, a `VERSION` that is not a release
date or is older than the last release, a `CHANGELOG.md` with no section for it,
a `HEAD` that is not signed by a key in `allowed_signers`, and a tag that
already exists. Verification happens *before* the tag is pushed, because a
pushed tag cannot be corrected — not pushed and then checked.

The assertions about a *tag* live in one function. `release:push` runs it before
publishing, `release:verify 2026-12-10` runs it on a tag that exists, and CI's
`release` job runs exactly that against a published tag — so the detector is the
same code as the gate, not a second implementation that can drift from it.
`release:preflight`, which `release:tag` runs first, is the other half: the
preconditions for a tag that does not exist yet.

### Checking a release locally

The signing keys are in the repository, so you can verify a commit, or the
commit a tag points at, without touching your git config:

```bash
git -c gpg.ssh.allowedSignersFile="$PWD/.github/allowed_signers" \
  verify-commit "2026-12-10^{commit}"
```

From a checkout that is all it takes; from anywhere else, fetch
`.github/allowed_signers` first and point `-c` at it. The release job's
`release:verify` runs the same check, which is why the file is committed rather
than kept in a machine's config.

Adopters pin the **tag**. The identity hash exists for the other direction: an
installed copy cannot know which tag it was cloned from, so `--version` and the
`check` summary line say which rules it is running, and each release note ends
with the hash it was cut at. The hash covers the files that together are the
protocol an adopter runs — `SKILL.md`, `assets/template`, `scripts/drs.py` —
which is why a wording change moves it and a release with no rule change does
not.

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
