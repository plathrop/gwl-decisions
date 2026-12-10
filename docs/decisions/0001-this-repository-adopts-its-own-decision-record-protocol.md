---
id: "DR-0001"
title: "This repository adopts its own decision record protocol"
summary: "The protocol binds this repository's maintainers, not only its adopters, including changes that land after this record."
date: "2026-12-10"
authors: ["deepseek-v4.1-flash"]
reviewers: ["Grey Lathrop"]
status:
  state: "Accepted"
supersedes: []
---

# DR-0001: This repository adopts its own decision record protocol

## Context

This repository ships a protocol for decision records together with the tool
that audits a corpus. Until now the protocol lived inside `gwl-agent-skills`, a
monorepo of skills that declined to keep records of its own. It has adopters
now: corpora written against the format, in repositories whose own records cite
the rules they are written under. The only account of why those rules are what
they are is a dated narrative in `EVIDENCE.md`, and the format is under active
change.

Two facts about the situation that this record must not pretend away. The
maintainer is one person, who will ratify their own records; the protocol
permits this explicitly and says the field records who signed, not that the
review was independent. And no release exists yet, so no record here can cite
a tag; provenance is the commit this record was written at.

## Decision

**The protocol binds this repository's maintainers, not only its adopters.**

### Scope of the commitment

Records in `docs/decisions/` govern the work done here, including changes to
the protocol itself and evolutions of it that land after this record. The
obligations `SKILL.md` places on an agent apply to changes in this repository:
consult the records before proposing, name the record followed by id, audit
before merging, leave `reviewers` to the ratifier, regenerate the index in the
same commit, and never rewrite a body to match what was built.

### This is not an adoption record

The protocol's adoption record exists for a retrofit, and its `legacy_bodies`
field names records whose bodies predate the section format. No body here
predates anything, so this record carries no `legacy_bodies`.

The adoption path does apply to this repository later, and that is part of what
is being adopted. When a format change makes a record here non-conforming, the
repair is the one offered to adopters — keep the body, demote the findings, and
name the ids in a record — rather than rewriting history to satisfy a checker
this repository wrote. This corpus will one day be its own legacy corpus.

### Provenance

Written against the protocol at commit `44debbef7579` on 2026-12-10, before the
first release. That commit is what this record was decided against; it is not
the ratification, which is the merge that lands this record, and the first
release will date from a later commit still. Provenance is a commit and not a
tag because no release exists yet.

## Consequences

- A new obligation exists for anyone working here, including the maintainer:
  a design conversation is not finished until the decision has a record or a
  deliberate statement that it does not need one.
- This corpus becomes a second thing to maintain, and it is the one thing in
  this repository whose authority is not the code. It will be cited,
  superseded, and amended, and any of those can be more work than the change
  that motivated it.
- The corpus is dogfood, not evidence. Its being green says the tool agrees
  with our own practice, which is the least interesting configuration in the
  world, and telling that apart from compatibility evidence is its own
  decision, not one this record makes.
- A reader of a rule now has three places to look, and telling them apart is
  itself a rule: `DR-0002`.

## Alternatives Considered

### No records here, as the monorepo decided

The monorepo's position was this:

> A record is for a corpus that is reviewed and ratified, and the artifact that
> ships from here is the skill itself: a records directory would be invisible to
> the adopter who loads `SKILL.md`.

It is right about the artifact — a records directory *is* invisible to an
adopter who loads `SKILL.md` — and wrong about why records exist, which is that
they are addressed to whoever comes next, not only to the person installing the
skill. The argument was also about that repository: this one has adopters whose
corpora depend on the format and who need to cite the reasoning behind a rule —
flint's [`DR-0007`](https://github.com/plathrop/flint/blob/main/docs/decisions/0007-decision-record-protocol-adoption.md) and
[`DR-0010`](https://github.com/plathrop/flint/blob/main/docs/decisions/0010-draft-has-one-meaning.md),
gwl-systems' [`DR-0019`](https://github.com/plathrop/gwl-systems/blob/main/docs/decisions/0019-decision-record-protocol-adoption.md)
— and a format under active change, which is exactly when someone needs to know
why a clause moved.
The decisive one is the first: a rationale that exists only in a document the
protocol does not govern cannot be cited by the people the rules bind. The
monorepo also had no better home: its evidence log was append-only prose with no
ratified state, no citable handle, and no lifecycle, and it was edited in place.
Adopting the protocol here is the smaller change than pretending that log is a
corpus.

### Records for repository engineering only

Layout, CI, releases, and tooling get records; the protocol's own rationale
stays in `EVIDENCE.md` and the skill's `README.md`. This keeps exactly one
authority for the protocol, which is a real virtue. It loses because the
rationale for a rule is the thing adopters ask for, and it would be the only
part of the protocol not governed by the protocol. `DR-0002` answers the
two-authorities worry directly instead of avoiding it.

### Records for everything, and the evidence log is deleted

Simpler: one home for anything explanatory. It loses the dated evidence that
records are supposed to cite — measurements like *the audit output was
byte-identical across three corpora while the change was semantically
breaking* are observations, not decisions — and it invites those numbers into
records, where each copy drifts from the one that can be checked.

### Do Nothing

Records continue to be reconstructed from tracker entries, pull request
bodies, and commit messages, by people who were not there, in a repository
whose entire subject is the claim that reconstruction is expensive and lossy.
The reasoning for the format survives in a frozen narrative, and the strongest
argument this repository can make to an adopter — *we are held to it too* — is
never made.

## References

- [`SKILL.md`](../../decisions/SKILL.md) — *Adopting this in an existing
  repository*, the path this record declines to use now and expects to use
  later.
- [`EVIDENCE.md`](../../EVIDENCE.md) — the pre-split narrative this record
  supersedes as the home of reasoning.
- `DRS-umlcjc` — the tracker epic that carries the first release.
- flint's [`DR-0007`](https://github.com/plathrop/flint/blob/main/docs/decisions/0007-decision-record-protocol-adoption.md)
  and [`DR-0010`](https://github.com/plathrop/flint/blob/main/docs/decisions/0010-draft-has-one-meaning.md),
  gwl-systems' [`DR-0019`](https://github.com/plathrop/gwl-systems/blob/main/docs/decisions/0019-decision-record-protocol-adoption.md)
  — adopters whose records need to cite this repository.
