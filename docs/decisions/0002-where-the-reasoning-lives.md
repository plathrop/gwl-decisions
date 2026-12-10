---
id: "DR-0002"
title: "Where the reasoning lives"
summary: "SKILL.md states rules, records carry the argument, EVIDENCE.md carries measurements, CHANGELOG.md carries release deltas."
date: "2026-12-10"
authors: ["deepseek-v4.1-flash"]
reviewers: ["Grey Lathrop"]
status:
  state: "Accepted"
supersedes: []
---

# DR-0002: Where the reasoning lives

## Context

Four artifacts in this repository can hold an explanation, and before this
record none of them had a stated job. `SKILL.md` states rules and, in places,
argues for them at length. `decisions/references/writing.md` holds worked
examples. `CHANGELOG.md` will hold release notes. And the pre-split narrative
in `EVIDENCE.md` holds a 216-line account of why the rules are what they are —
written for a repository that kept no records, so it was the only home the
argument had.

Now that records exist (`DR-0001`) there are two homes for the same
explanation, which is the failure mode this protocol warns about in a
different guise: [flint](https://github.com/plathrop/flint) ended up with two
authorities for its record format
after adopting it, and the repair there was the same one needed here — say
which artifact is authoritative and let the other one stop growing.

The pressure is not hypothetical. The first thing a contributor does with a
new rule is explain it, and the file they are editing decides where the
explanation goes. Without a rule, prose accumulates in whichever file is
already open, and `SKILL.md` — the adopter-facing document — grows arguments it
is supposed to state as rules.

## Decision

**Each artifact has one job, and an explanation goes to exactly one of them.**

| Artifact                 | Holds                                                                                                                     | Never holds                                                          |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| `decisions/SKILL.md`     | The normative protocol. Stated as rules, with the rejected alternative named in a line.                                   | The argument for a rule.                                             |
| `docs/decisions/DR-*.md` | A decision: what was chosen, what lost, and why. Superseded rather than rewritten; amended only by its justifying record. | Implementation detail, or a restatement of what `SKILL.md` requires. |
| `EVIDENCE.md`            | What was observed or measured, with method and date.                                                                      | What to do about it.                                                 |
| `CHANGELOG.md`           | What a release changed **for an adopter**.                                                                                | A diff, or a rule's rationale.                                       |
| `decisions/references/`  | Depth needed while doing the work: worked examples, format notes.                                                         | Authority of any kind.                                               |
| `README.md` (both)       | What this is, how to install it, what the shape is.                                                                       | Reasoning about a decision.                                          |

Three rules make the table enforceable:

1. **An entry that starts arguing for a change belongs in a record.** That
   test, applied to an `EVIDENCE.md` entry or a `SKILL.md` paragraph, moves it
   without any judgement about whether it is good writing.
2. **`SKILL.md` states the rule and names the rejected alternative in one
   line.** A reader who would propose the alternative learns it was considered
   and can see why it lost before opening a record; the line also keeps the
   rules legible to an agent that will never load the corpus.
3. **When `SKILL.md` and a record disagree about the protocol, `SKILL.md`
   wins, and the record is superseded — never edited to match.** A record is
   evidence of what was decided; if the protocol now says something else, the
   decision moved and that is a supersession. Editing the record to agree would
   make the corpus a description of the current text, which is the one thing it
   is not for.

The pre-split narrative in `EVIDENCE.md` stays as written, under an editor's
note saying what it is: the argument for the rules as they stood before this
repository kept records, not a second opinion, and not to be updated.

## Consequences

- Contributors must choose a home before writing, and the wrong choice is
  visible rather than silent: an argument in `SKILL.md` is now a review
  finding, not a style preference.
- The corpus takes on the job the README used to do badly, and it can only do
  it if records are written for the rules that move — an empty corpus with a
  good `EVIDENCE.md` is the failure this record is meant to prevent.
- `SKILL.md` carries fewer arguments and more rules, which is a change in this
  document's own history: it currently carries rationale that this record
  reclassifies. That does not make the file shorter in the long run — the
  protocol grows, and rules are what it should grow by — and moving the argument
  that is there now is follow-up work, not a consequence of ratifying this
  record. The one-line-alternative rule is the standard it moves toward.
- Two documents now describe the protocol to humans — `SKILL.md` and its
  `README.md` — and the split between them is by audience, not by subject:
  the protocol versus the skill as an artifact. That boundary was not decided
  here and has not needed to be yet; if it starts to blur, it earns its own
  record.

## Alternatives Considered

### The monorepo's arrangement: the README's evidence log is authoritative

Everything explanatory lives in one dated, append-only section of
`decisions/README.md`, and there are no records. One home, no ambiguity, and it
worked well enough to produce the current protocol. It loses for the reason in
`DR-0001`: the log is not governed by the protocol, cannot be cited by id, has
no ratified state, and is edited in place, which is precisely what this
protocol says destroys evidence. Keeping it authoritative beside a corpus would
make it the second authority.

### Records for everything, including measurements

Fold `EVIDENCE.md` into the corpus: a record per finding, with the numbers
inside it. Tempting for the tidiness. It loses because a measurement is
reusable and a decision is not: *audit output was byte-identical across three
corpora while the change was semantically breaking* supports the changelog
argument, the compatibility-corpus argument, and the release-notes argument,
and copying it into three records means three copies that drift. Records cite
observations; they do not own them.

### Put the argument in `SKILL.md` and delete the rest

One document, no navigation problem. It fails on length and audience together:
`SKILL.md` is loaded by an agent at the moment it acts, and every paragraph of
argument is context spent before the first useful instruction. The portability
requirement also makes it wrong — an opinionated protocol reads fine, a
216-line historical justification inside a runtime protocol does not.

### Do Nothing

The dated log keeps growing while the corpus starts, and within a month this
repository has two explanations for every rule. The one that wins by default is
the one that is easier to append to, which is the README, and the corpus
becomes a formality that is read by nobody and ratified by rote.

## References

- `DR-0001` — the adoption that makes this split possible.
- [`EVIDENCE.md`](../../EVIDENCE.md) — the pre-split narrative, and the
  discipline its new entries follow.
- [`SKILL.md`](../../decisions/SKILL.md) — *Three kinds of artifact*, the
  taxonomy this record applies to the repository that ships it.
- [`AGENTS.md`](../../AGENTS.md) — the table above, as an instruction to
  whoever works here.
