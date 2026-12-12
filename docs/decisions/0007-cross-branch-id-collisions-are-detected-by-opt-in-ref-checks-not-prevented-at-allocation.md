---
id: "DR-0007"
title: "Cross-branch id collisions are detected by opt-in ref checks, not prevented at allocation"
summary: "drs.py new allocates from the working tree only; cross-branch id collisions are caught by opt-in check --ref comparing title and date."
date: "2026-12-12"
authors: ["google/gemini-4-neon"]
reviewers: ["Grey Lathrop"]
status:
  state: "Accepted"
supersedes: []
---

# DR-0007: Cross-branch id collisions are detected by opt-in ref checks, not prevented at allocation

## Context

Record ids (`DR-NNNN`) are allocated sequentially from the managed records in
the working tree. When two branches draft records concurrently, both can claim
the same number.

A duplicate id within one working tree is already an error, and a colliding new
record often surfaces as a rebase conflict on the generated index. The silent
failure is cross-record citations: if branch A allocates `DR-0026` and `DR-0027`
while another branch merges an unrelated `DR-0026` and `DR-0027` onto `main`, a
citation to `DR-0027` written on branch A resolves cleanly after rebase to the
wrong decision. A dangling citation fails the audit loudly; a retargeted one
passes it.

`drs.py check` is also required to run against directories that are not git
repositories or whose enclosing repository is unrelated to the corpus —
including compatibility fixtures and the adopter scratch corpus (`DR-0005`) —
and the protocol itself does not require git.

## Decision

**`drs.py new` allocates from the working tree only. Cross-branch id collisions
are detected by an opt-in `--ref <ref>` flag on `drs.py check`, never prevented
at allocation time.**

1. **Opt-in and hermetic by default.** `check` runs no git commands unless at
   least one `--ref` is passed. `--ref` is repeatable so a caller can check
   against `origin/main` and sibling branches in one pass.
2. **Silent without git; loud on bad refs.** When `--ref` is passed and `git` is
   absent or the records directory is not inside a git worktree, the ref check
   skips silently. When `git` is available inside a git repository and a named
   ref does not resolve to a commit, `check` reports an error finding (without
   aborting the remaining refs or the corpus audit) rather than reporting green
   while checking nothing. A valid ref whose tree does not yet contain the
   records directory (such as an initial adoption pull request) yields zero
   records and zero findings.
3. **Compare identity, not uniqueness or bytes.** For every id present in both
   the working tree and the ref, `check` compares `(title, date)` — immutable
   facts about which decision the record names. Records present on only one side
   are normal in-flight divergence and produce no finding; formatting passes,
   ratification, lifecycle transitions, and amendments do not change `(title,
   date)` and produce no false positives.
4. **Warning by default; error under `--strict`.** A shared id whose `(title,
   date)` disagrees with a ref is a `ref` warning under default `check` (exit 0
   for exploratory local checks) and promoted to an error under `--strict` (exit
   1 so CI catches a collision before merge).
5. **Workflow discipline.** Authors allocate record ids as late as the work
   allows, narrowing the window in which parallel branches claim the same
   number.

## Consequences

- `drs.py check` stays hermetic for scratch corpora, frozen fixtures, and
  environments without git, while CI or a pre-review habit can pass
  `--ref origin/main` to catch collisions before merge.
- Detection is only as fresh as the local ref: a CI job or developer must fetch
  `origin/main` (or the target ref) before `--ref origin/main` can see recent
  merges. In a depth-1 shallow checkout (such as `actions/checkout`'s default),
  `origin/main` does not exist until fetched, so `--ref origin/main` reports an
  error rather than silently checking nothing.
- Comparing directly against `<ref>` without filtering by merge-base works in
  shallow clones and catches both pre-rebase collisions and post-rebase
  accidental overwrites. The cost is that a deliberate typographic edit to an
  already-merged record's `title` triggers a `ref` finding against `origin/main`
  under `--strict`.
- A prose-only citation that was silently retargeted *after* an unchecked rebase
  cannot be recovered retroactively once the working tree's record matches
  `origin/main`; the check must run before or alongside rebasing.
- Allocating ids late means drafting a record without its final id until near
  review, which is a habit the tool cannot enforce.

## Alternatives Considered

### Allocate from `origin/main` (or remote refs) in `drs.py new`

Teaching `new` to scan `origin/main` or all remote branches before picking the
next number looks like prevention. It loses twice: it swaps one race for another
(an id free on `origin/main` can still be taken by an unmerged or unfetched
branch), and it scaffolds a number that does not follow the working tree's own
records or creates a gap that hides the fact that the branch is behind `main`.

### Compare against `origin/main` automatically on every `check`

No flag to remember, so collisions are always caught. It loses because `check`
is run against scratch corpora inside other repositories (`tests/adopter.sh`),
frozen fixture directories, and hosts without git — and not every repository's
default remote or branch is `origin/main`. Guessing a ref breaks hermeticity.

### A separate subcommand (`drs.py compare` or `drs.py collisions`)

Keeps `check` purely local and gives cross-ref inspection its own home. It loses
because adopters already run `drs.py check --strict` as their single audit
command; a fourth subcommand splits auditing across two invocations and is easy
to forget to add.

### Keep ref collisions as non-fatal `judgement` warnings under `--strict`

Avoids ever failing `--strict` on a legitimate title typo fix on a merged
record. It loses because one-sided new records and amended existing records
never produce a `ref` finding, so every `ref` finding is a genuine `(title,
date)` conflict on an already-claimed id — exiting 0 under `--strict` would let
a guaranteed merge collision pass green.

### Do Nothing

Parallel branches keep colliding silently when both claim the same id, leaving
detection to luck (an index rebase conflict) and leaving retargeted
cross-references invisible to `check`.

## References

- [`SKILL.md`](../../decisions/SKILL.md) — *File naming* and *Tooling*, where
  late allocation and `check --ref` are stated as rules.
- [`drs.py`](../../decisions/scripts/drs.py) — `check_refs` and `--ref` on
  `check`.
- `DR-0005` — why `check` must stay hermetic against scratch corpora and frozen
  fixtures.
- this repository's tracker, `DRS-mz9p8s` — the observed collision and the
  problem statement this decision answers.
- this repository's tracker, `DRS-kvq59h` — the citation-resolution rule whose
  silent cross-branch counterpart this closes.
