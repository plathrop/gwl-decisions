---
id: "DR-0006"
title: "A release carries a rendering of its tag, and an adopter may vendor it"
summary: "A release publishes the skill at its tag as a tarball, re-derivable from it; vendoring that extraction is supported, forking is not."
date: "2026-12-12"
authors: ["deepseek-v4.1-flash"]
reviewers: ["Grey Lathrop"]
status:
  state: "Accepted"
supersedes: []
---

# DR-0006: A release carries a rendering of its tag, and an adopter may vendor it

## Context

`DR-0004` settled what a release *is* and left distribution undecided on purpose:
"A release publishes the tag and nothing else", with the reasoning that
`DR-0003` had deferred transport and a forge's per-tag archive is the forge's
business rather than this repository's. That left every adopter three bad
options for running the audit in CI: install a skill that had nothing installable
(option a), vendor a copy the protocol text forbade (option b), or reimplement
the checks (option c). None of them was taken, and the gap was not hypothetical:
gwl-systems' CI fetched the skill from a sibling repository with an implicit
token, and the day that repository went private the `drs` step died with
`remote: Repository not found` and exit 128 — a message that reads like a typo,
on every run, with nothing in the adopter's control to fix (the gwl-systems
tracker, `GWLS-quvfjb`).

The protocol's own prohibition was written against a different situation. When
the tool could only be had by cloning a monorepo at an arbitrary commit, a
repo-local copy really was an unversioned second implementation: nobody could say
which revision it was, and `--version` had not been built yet. `DR-0004` then
built exactly the missing part — a release an adopter can pin, and an identity
hash that says which rules an installed copy is running. The premise of the
prohibition changed; the sentence did not.

Two measurements shaped the rest. A forge's per-tag source archive is the *whole
repository* — records, tests, evidence — so extracting it does not give an
adopter the artifact, it gives them a second copy of this repository. And archive
output is a function of the machine that produced it rather than of the tag:
`git archive` of a tree stamps every entry with the current time, and of a commit
it is stable across runs but takes its modes from `git config tar.umask`, so the
same tag renders differently on two machines (`EVIDENCE.md`). A published checksum
over a rendering nobody can reproduce is a checksum over nothing.

## Decision

**A release publishes the tag, and one rendering of it. An unaltered extraction
of that rendering is an installation; an edited one is a fork.**

This **amends `DR-0004`**: clause 6 there said a release publishes the tag and
nothing else, no release object, no packaged artifact, no installer. What replaces
it is the asset described below — a tarball of the skill at the tag, its checksums
and a build provenance attestation — and the two Consequences of `DR-0004` that
followed from it (`this is a release check, not a release build`, and `nothing but
a ref is published, so a consumer that cannot clone has to be handed a URL`) are
amended with it. Everything else in that record stands: the tag is still what an
adopter pins, still immutable, still cut only after `verify` has checked the
commit's signature and its place on `main`.

It is an amendment and not a supersession because clause 6 was a scope statement,
not a prohibition: it ended by saying distribution "is its own decision, not made
here", and `DR-0004`'s own Consequences placed the clone-only limitation "in the
distribution question rather than in this record, which does not pretend it is
solved". A reader of that record learns that artifacts were undecided. This is the
decision it deferred.

### The asset

1. A release publishes `decisions-<tag>.tar.gz`: the `decisions/` tree at the
   tag, and nothing else from this repository, with `SHA256SUMS` beside it and a
   build provenance attestation.
2. **The tag remains the authority.** The asset is re-derivable from it, and
   `release:verify-asset <tag> <file>` re-derives and compares. The asset
   therefore carries no trust of its own, and an adopter never has to trust the
   archiver that produced it.
3. **Rendering is deterministic.** Entries sorted, every timestamp the tagged
   commit's, ownership `0/0` with no names, modes normalized to `0755` for
   directories and executables and `0644` otherwise, gzip header timestamp zero.
   Measured: the same tag renders to the same sha256 a second later, and again
   under a different `git config tar.umask`, which `git archive` alone does not
   do — it takes its modes from that setting, so the same tag renders `0775/0664`
   on one machine and `0700/0600` on another.
4. **Verification compares content, not the archive.** Path, executable bit and
   bytes. Tar and gzip versions disagree about headers, and a check that only
   passes on the archiver that produced the file would fail on an adopter's
   machine for a reason unrelated to the release.
5. **Publication is a workflow, on the tag.** It verifies the tag with the same
   function `push` runs, renders, attests provenance, creates the release as a
   draft, attaches the files, publishes, and then runs the adopter's path against
   what it just published. A re-run refuses rather than modifying a release.

### Adoption

6. Two modes are supported, differing only in where the extraction lives:
   **fetched** (download at check time, verify the checksum) and **vendored**
   (unpack into the repository, commit it, upgrade by replacing the directory
   whole). Vendored is what a repository that rebuilds from description needs,
   because it survives the network being unavailable.
7. **The protocol names no directory.** It says to extract wherever your harness
   looks for skills, because transport is not the artifact and one harness's
   discovery rules must not decide the shape of a protocol meant for all of them
   (`DR-0003`). A repository that adopts the protocol may name its own directory;
   that is the adopter's choice, not the protocol's.
8. **Support window:** the last thirty days of releases, and never fewer than the
   last three, regardless of age.
9. **We support releases, not forks.** A fork is the adopter's call and the
   adopter's maintenance, and nothing here prevents one. There is no enforcement
   mechanism, deliberately: the identity hash is still printed, so a fork can
   still say what it is, and a gate would exist to police a decision that is not
   ours.

## Consequences

- An adopter's CI can run the audit with no cross-repo credential, and with no
  network in vendored mode. A private sibling repository cannot break it, which
  is the failure this record is partly a response to.
- The cost of vendoring is a duplicated tree in every adopting repository and an
  upgrade diff the size of the skill. That diff is reviewable precisely because
  the tree is not supposed to be edited; a diff that contains changes is the
  signal that someone made it a fork.
- "Supported" and "retained" are now different things, and the distinction is
  forced rather than chosen: with release immutability enabled, an asset cannot
  be deleted, and the tag ruleset refuses tag deletion. The window therefore says
  which releases are supported; it cannot and does not delete anything.
- An incorrect asset is repaired by another release, never by re-cutting one —
  the same rule `DR-0004` set for tags, now with a file attached to it.
- The attestation is close to redundant, because the tag already establishes the
  provenance the checksum protects. It is kept because a consumer may ask for
  one and it costs a step in a workflow nobody runs by hand.
- A vendored tree can fall out of date with the record that pins it, silently.
  Nothing detects that, and nothing can: the record is prose. The mitigation is
  habit — the release named in the record and the `VERSION` inside the tree are
  the same fact written twice, and upgrading one means upgrading both.
- `DR-0006` records a false trail worth closing: before releases existed, the
  only way to pin a tool was to write a content hash into a record's prose, which
  is what flint did and what `DR-0003` records as the reason releases were needed.
  Such a hash goes stale in silence and names no rule set. A release is what gets
  pinned now; an identity hash stays in the records that already carry one, as
  evidence of what ran, and does not become wrong when a later release changes it.

## Alternatives Considered

### The forge's per-tag source archive

Free, universally available, and cacheable. It loses because it is the whole
repository rather than the skill: an adopter following those instructions ends up
with this project's records, evidence and tests in their tree, and a checksum
that covers none of the things they actually run.

### A git submodule pinned to the tag

Pins a commit, is verifiable, and needs no new distribution machinery. It loses
because it needs git in the consumer's install path, is a poor fit for a
convergence system that already declares what it installs, and does not solve the
case that motivated this — a check that must run with no network.

### Enforce it: assert the identity hash in the adopter's CI

Mechanically distinguish a release extraction from a fork by failing when
`--version` does not print the pinned hash. Tempting, and it was drafted. It
loses because it converts a support statement into a policing mechanism: an
adopter who deliberately patches the tool would have to disable a check that
exists only to tell them their decision was not ours to make. The hash is still
printed in every `check` summary, so attribution is available to anyone who wants
it, and the record states what is supported.

### Delete old releases on the retention window

The reading of "retention" that needs no prose. It loses because it contradicts
two constructions this repository already relies on — release immutability
forbids deleting an asset, and the tag ruleset forbids deleting a tag — and
because a pinned tag that disappears is worse for an adopter than a pinned tag
that is merely unsupported.

### Publish nothing, and let each adopter build from a clone

Zero supply chain of our own. It loses because it is where we started: the
adopter needs a full checkout and git, the identity of what they built is
whatever the archiver produced, and there is nothing to verify against except the
tag they already had.

### Do Nothing

Adopters keep the workaround they had, which is to fetch the skill from a
checkout at a commit and hope the repository is visible. It was measurably
fragile and it produced no artifact anyone could point at.

## References

- `DR-0003` — why transport was left undecided, and why a harness's rules must
  not decide it.
- `DR-0004` — releases, immutability, and the identity hash this record builds
  on; amended here at clause 6.
- [`CHANGELOG.md`](../../CHANGELOG.md) — the release that carries the first asset,
  and what changed for an adopter.
- [`EVIDENCE.md`](../../EVIDENCE.md) — the `git archive` measurements: tree versus
  commit invocation, and the modes following `tar.umask`.
- [`scripts/release.py`](../../scripts/release.py) — `build` and `verify-asset`,
  the pair this record's rendering claim rests on.
- the [gwl-systems](https://github.com/plathrop/gwl-systems) tracker,
  `GWLS-quvfjb` — the cross-repo checkout failing on a visibility change, which is
  the failure this is partly a response to.
- this repository's tracker, `DRS-mldfrn` (distribution) and `DRS-tp184n` (the
  adopter-shaped CI job).
