---
id: "DR-0003"
title: "The protocol moves to its own repository"
summary: "Own repository, no history carried, artifact-first layout; transport deliberately undecided."
date: "2026-12-10"
authors: ["deepseek-v4.1-flash"]
reviewers: []
status:
  state: "Accepted"
supersedes: []
---

# DR-0003: The protocol moves to its own repository

## Context

`gwl-agent-skills` houses six skills. `decisions` is the only one with a
format, a tool, a template, external adopters, and a need for a release
process — and the monorepo has none of the machinery that implies: no tags, no
changelog, no published artifact, one shared CI, and no way for an adopter to
say which revision of the protocol it is running.

The identity problem is concrete. Flint's
[`DR-0007`](https://github.com/plathrop/flint/blob/main/docs/decisions/0007-decision-record-protocol-adoption.md) pinned
`drs.py 7d0bb223e7f3` in its References; the tool has since moved twice
(`97788e9f7219`, then `9e5ea034d6e7`) inside a repository that publishes
nothing, and each move was a hand edit to record prose. The protocol's
identity is currently "whatever content hash the tool printed when someone ran
it".

The monorepo's CI cannot test the thing adopters need either: it runs the tool
from a checkout, where the tool is in-tree — the one configuration no adopter
has. Every green run there is evidence about a setup nobody else uses.

The tracker entry that opened this (`DRS-kvj85d`, filed 2026-11-26) proposed
preserving history with a subtree split. It also left the distribution
mechanism and the audit's policy status to separate items, on the reasoning
that a repository makes both easier.

## Decision

**The decisions skill, its tooling, and its documentation live in this
repository, and `gwl-agent-skills/decisions` is retired in favour of it.**

### No history is carried over

The moved prose cites no pull request numbers, commit hashes, or tracker ids
from the monorepo — checked before the move, and a property worth re-checking
if anything else is ever moved out of there. The usual argument for preserving
history is that the reasoning behind a line is only in the commits, and the
monorepo's prose had already been written to avoid depending on them.

What history would have given us — blame on a rule — is better served by
records, which say what was decided and what lost, and by `EVIDENCE.md`, which
says what was measured. A commit message is the artefact this protocol exists
because nobody reads.

### The artifact comes first, and the layout follows it

`decisions/` is the artifact: `SKILL.md`, `references/`, `assets/`, `scripts/`,
`VERSION`. Everything else is repository material — `AGENTS.md`, `README.md`,
`CHANGELOG.md`, `EVIDENCE.md`, `tests/`, `docs/decisions/`, config.

The test suite lives at `tests/`, outside the artifact, so the installed copy
ships no tests. The corpus lives at `docs/decisions`, the path the protocol
defaults to, so this repository exercises the configuration adopters get rather
than a custom one. `--dir` already exists for an adopter who wants a different
location; this repository does not need one, and an environment variable for it
would let the audit pass against a directory nobody intended.

### Transport is deliberately not decided

How the artifact reaches a user — a clone at a tag, a copy, a symlink, a
harness's package installer — can change later without altering this
repository's layout, and choosing one now would let a single harness's
discovery rules decide the shape of a harness-agnostic protocol. Harness
packaging is also a different thing from what it sounds like: a package that
carries only a skill bundles no executable extension, so it is not an
"extension" at all, and the convenience it buys is one install command.

## Consequences

- Two repositories to keep coherent while the copy in `gwl-agent-skills` still
  exists. It must be retired in the same change as the dotfiles entries that
  symlink it, or the skill silently disappears from every host that already
  installs it.
- Adopters see a new URL and nothing else for now: no record body needs to
  change, and none may be rewritten to chase a link. A forwarding note at the
  old path is a courtesy, not a requirement.
- The monorepo loses the argument that the skill's shared CI covered it, which
  is the point — this repository's CI can run the adopter-shaped job.
- The other five skills remain where they are until they are moved the same
  way; this record decides the shape for them, not just for this one.

## Alternatives Considered

### Subtree split or filter-repo, history preserved

The original proposal, and the default instinct when extracting a directory
into its own repository. It loses twice: there is nothing in the moved prose
that depends on the history, so the split would import a commit graph whose
subjects are about other skills; and the preservation would give the new
repository a first commit that is not its first act.

### Stay in the monorepo and add tags there

Cheapest by far, and it does deliver pinning: a tag is a tag. It loses because
a tag names the monorepo, not the protocol — "which rules am I running?" still
has no answer when six skills share a revision — and because the adopter-shaped
CI job would have to run inside a repository whose layout is not the artifact's.

### The repository's root is the skill

One less directory, and the repository *is* the artifact, which is elegant for
a single-skill repository. It loses because it leaves nowhere for the project
material that is not part of the skill — starting with this corpus, which would
then ship inside every installed copy — and because every install path would
have to rename a directory called `skill` to get a usable skill name.

### A custom records directory behind an environment variable

Sidesteps the cosmetic confusion of `decisions/` beside `docs/decisions/`. It
loses on the failure mode that matters more than cosmetics: an exported
`DRS_DIR` that survives in a shell or a CI environment makes `check` pass
against a corpus nobody meant to check, silently. A flag on the command line is
visible; an environment variable is not.

### Do Nothing

The skill keeps shipping from a repository that publishes nothing, adopters
keep pinning content hashes into record prose by hand, and the protocol's
identity remains "the file's current bytes". Every wording change is then a
lie in somebody else's corpus.

## References

- `DRS-kvj85d` — the tracker entry that opened this, with the design analysis
  this record narrows and partly rejects.
- `DRS-mldfrn` — the no-vendoring problem, most of which this extraction
  answers.
- flint's [`DR-0007`](https://github.com/plathrop/flint/blob/main/docs/decisions/0007-decision-record-protocol-adoption.md)
  and [`DR-0011`](https://github.com/plathrop/flint/blob/main/docs/decisions/0011-output-shapes-are-flints-own.md)
  — the pinned `drs.py` hashes, as evidence of the identity problem.
- `DRS-umlcjc` — the tracker epic for the first release.
- `DRS-n81kr7` — retire `decisions/` from `gwl-agent-skills`, together with the
  dotfiles entries that symlink it.
- `DRS-uwkv9e` — repoint gwl-systems and flint at the installed skill.
