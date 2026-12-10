---
id: "DR-0003"
title: "The protocol moves to its own repository"
summary: "Own repository, no history carried, artifact-first layout; transport deliberately undecided."
date: "2026-12-10"
authors: ["deepseek-v4.1-flash"]
reviewers: ["Grey Lathrop"]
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

Adopting it is high-friction. Installing the skill means symlinking a working
checkout of the monorepo. There is nothing to pin, because nothing is published,
so the protocol's identity is whatever content hash the tool printed when
someone ran it: flint's
[`DR-0007`](https://github.com/plathrop/flint/blob/main/docs/decisions/0007-decision-record-protocol-adoption.md) pinned
`drs.py 7d0bb223e7f3`, the tool has since moved twice (`97788e9f7219`, then
`9e5ea034d6e7`), and each move was a hand edit to record prose.

The monorepo's CI runs the tool from a checkout, where the tool is in-tree, so
no job there exercises the configuration an adopter has.

## Decision

**The decisions skill, its tooling, and its documentation live in this
repository, and `gwl-agent-skills/decisions` is retired in favour of it.**

### No history is carried over

The moved prose cites no pull request numbers, commit hashes, or tracker ids
from the monorepo. The usual argument for preserving history is that the
reasoning behind a line is only in the commits, and the monorepo's prose had
already been written to avoid depending on them.

What history would have given us — blame on a rule — is better served by
records, which say what was decided and what lost, and by `EVIDENCE.md`, which
says what was measured.

### The artifact comes first, and the layout follows it

`decisions/` is the artifact: `SKILL.md`, `references/`, `assets/`, `scripts/`,
`VERSION`. Everything else is repository material — `AGENTS.md`, `README.md`,
`CHANGELOG.md`, `EVIDENCE.md`, `tests/`, `docs/decisions/`, config.

The test suite lives at `tests/`, outside the artifact, so the installed copy
ships no tests. The corpus lives at `docs/decisions`, the path the protocol
defaults to, so this repository exercises the configuration adopters get rather
than a custom one. `--dir` exists for an adopter who wants a different location.

### Transport is deliberately not decided

How the artifact reaches a user is a separate concern that can move later
without altering the repository layout; choosing one now would let a single
harness's packaging rules shape a harness-agnostic protocol, so it is a separate
decision.

## Consequences

- Two repositories to keep coherent while the copy in `gwl-agent-skills` still
  exists. It must be retired in the same change as the dotfiles entries that
  symlink it, or the skill silently disappears from every host that already
  installs it.
- Adopters see a new URL and nothing else for now: no record body needs to
  change, and none may be rewritten to chase a link. A forwarding note at the
  old path is a courtesy, not a requirement.
- The monorepo loses the argument that the skill's shared CI covered it: a job
  shaped like an adopter's own configuration is possible here, and is tracked as
  `DRS-tp184n` rather than written.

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
- `DRS-tp184n` — the adopter-shaped CI job the extraction makes possible.
- `DRS-n81kr7` — retire `decisions/` from `gwl-agent-skills`, together with the
  dotfiles entries that symlink it.
- `DRS-uwkv9e` — repoint [gwl-systems](https://github.com/plathrop/gwl-systems)
  and [flint](https://github.com/plathrop/flint) at the installed skill.
