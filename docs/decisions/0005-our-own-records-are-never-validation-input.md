---
id: "DR-0005"
title: "Our own records are never validation input"
summary: "Compatibility evidence comes from frozen fixtures; if a record here is useful as test data, copy it and freeze the copy."
date: "2026-12-10"
authors: ["deepseek-v4.1-flash"]
reviewers: ["Grey Lathrop"]
status:
  state: "Accepted"
supersedes: []
---

# DR-0005: Our own records are never validation input

## Context

This repository now contains both the format and a corpus written in it, and
the obvious way to test the format is the corpus sitting right there. It is
real, it is ratified, and it is free.

The trap is the one the monorepo's CI already fell into in a different form: it
ran the tool from a checkout, where the tool lived in-tree, and every green run
was evidence about a configuration no adopter has. A test corpus that lives in
the same repository as its author and evolves with it has the same defect one
level up — it can only prove that the tool agrees with the practice of the
person who wrote both.

The two things being conflated are genuinely different. A **dogfood check**
asks whether this repository's own records still pass, and its failure is a
real finding about the records. A **compatibility check** asks whether an
adopter's corpus — written against an older revision, in a shape the protocol
once accepted — still passes, and its failure means the release is breaking.
Folding them together makes the second unreachable, because our corpus will
always be edited toward whatever the tool now does.

## Decision

**`docs/decisions/` is this repository's corpus and nothing else. It is not a
fixture, and no test may read it.**

1. Compatibility evidence comes from a **frozen fixture corpus**: records in
   every shape the protocol has ever accepted, kept passing across releases,
   and not revised when this repository's own practice moves. A fixture is a
   record of what the format once accepted, so changing one is a change to the
   compatibility claim.
2. **If a record here is interesting as test data, copy it and freeze the
   copy.** The copy may be reduced, re-dated, or given different prose; the
   original may not be touched, because a record is evidence. The asymmetry is
   the point: extraction into a fixture is a maintenance act, and editing the
   original is falsification.
3. **CI keeps the jobs distinct**, and they are reported distinctly: today the
   unit suite and `check --strict` on this corpus, and once the fixtures exist,
   `check` against them. A green dogfood job is never reported as compatibility
   evidence, and a release is not described as compatible on the strength of
   it.
4. A fixture corpus is not a corpus: it is never ratified, never appears in an
   index of decisions, and its records are not cited as decisions. Its
   authority is limited to "the tool must still accept this".

## Consequences

- Every accepted format shape must be turned into a fixture at the moment it is
  accepted, or the compatibility guarantee quietly narrows. That is a habit, and
  nothing mechanical enforces it yet: the fixture corpus is `DRS-xr2lmx` and the
  job that would check it at a tag is `DRS-tp184n`. Until both exist this record
  is a policy about evidence, not a claim that compatibility is measured.
- The fixture corpus will drift from current practice on purpose, and someone
  will eventually want to "clean it up". The comment above it has to explain
  why it looks wrong, or a tidy-up becomes a lost compatibility guarantee.
- Two sources of green in CI can be misread as one. Naming them distinctly in
  output and in the release note is cheap and is the whole defence.
- This repository's own records can still be *copied* into the fixtures, so
  nothing is lost by the prohibition — only the shortcut of testing against
  something that moves.

## Alternatives Considered

### Use `docs/decisions/` as the fixture corpus

Free, real, and always current. It loses because "always current" is the
defect: a format change would be accompanied by edits to the only corpus that
could have caught it, and the check would pass by construction. This is also
the reason the monorepo's in-tree CI run was weak evidence, in a form that is
harder to see.

### Generate fixtures from our corpus with a script

Better than using it directly: the generated copies could be frozen at
generation time. It loses because the generator's output is whatever the
current tool emits, so the shapes it can produce are exactly the shapes the
current tool accepts — the dialect regressions this is meant to catch are the
ones it cannot generate. Fixtures have to be historical, which means written
once by hand and kept.

### Rely on the changelog instead

One signal instead of three, and the changelog is the only thing that can carry
semantic change anyway. It loses on the dialect half: a human reading release
notes will not think to check that a wrapped `status.by` list still parses, and
that is exactly the kind of break that reaches adopters. The corpus catches
what a human does not think to test; the changelog says what a corpus cannot.

### Do Nothing

The first incompatible change ships with a green audit on our own records,
because they were edited alongside it, and the release notes become the entire
compatibility claim — with nothing mechanical behind them.

## References

- `DR-0001` — the adoption that created this corpus.
- `DR-0004` — releases, whose compatibility claim this record is about.
- `CHANGELOG.md` — what the audit cannot see and a release note must say.
- `DRS-kvj85d` — the tracker entry that opened the extraction, whose central
  argument was that in-tree CI evidence is evidence about the wrong
  configuration.
- `DRS-xr2lmx` — the frozen fixture corpus: every shape the format has accepted.
- `DRS-tp184n` — the adopter-shaped job that checks the fixtures at a tag.
