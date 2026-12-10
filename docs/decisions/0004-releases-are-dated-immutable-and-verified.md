---
id: "DR-0004"
title: "Releases are dated, immutable, and verified"
summary: "Adopters pin dated immutable tags; the tagged commit must be signed and on main, checked before the tag is pushed."
date: "2026-12-10"
authors: ["deepseek-v4.1-flash"]
reviewers: []
status:
  state: "Accepted"
supersedes: []
---

# DR-0004: Releases are dated, immutable, and verified

## Context

Two different questions kept being answered with one device, which is why
neither was ever settled: *what does an adopter pin?* and *which rules is this
installed copy running?* Flint pinned `drs.py` content hashes in its record
prose; the hash moved twice in one pull request while `SKILL.md` changed for
unrelated reasons. A pinned hash therefore both under-identified the protocol —
the prose is part of it, and the prose moved without moving the hash — and
over-signalled change, since every edit to a sentence made every pin stale.

Meanwhile the repository published nothing: `git tag` was empty, so "release"
meant nothing at all.

The protocol's own audit is where trust is placed, and it takes its
instructions from files on disk. A user who cannot say which revision of those
files they are running cannot say what they were checked against, which makes
the audit's output unattributable outside the one repository that runs it from
a checkout.

## Decision

**A release is a dated, signed, immutable tag. An adopter pins the tag; the
tool reports the release and a hash of its normative surface.**

### Releases

1. Tags are dates: `YYYY-MM-DD`, with a trailing letter `a`–`z` for a second
   release in the same day. No `v` prefix, and no semantic version. The tag
   names a revision; `CHANGELOG.md` carries what it means. A number is a proxy
   for the tag, the changelog, and a compatibility corpus, and it can be bumped
   with none of the three true.
2. The date is the release date, not the commit date, so a tag cut a day after
   the work does not lie about when the work was released.
3. Tags are **annotated and immutable**. Immutability is a repository rule,
   not a promise: a tag ruleset refuses deletion and non-fast-forward updates,
   and it is applied before the first tag exists, because a rule that arrives
   after the first tag is a rule with a privileged exception. A release that is
   wrong is followed by another release; it is never re-cut, and adopters never
   have to wonder whether a tag they pinned still names what it named.
4. Tags are **annotated and not required to be signed**. A release rests on two
   properties instead, and a tag signature is neither: the tag is immutable, and
   the tagged commit came through `main` — signed, and an ancestor of it. A tag
   signature attests a tag object whose only content is a message; the commit
   signature already attests the code, and immutability freezes the pin, so
   signing the tag adds ceremony without adding a property. The procedure
   asserts both before the tag is pushed — `git verify-commit` against the
   committed `allowed_signers`, and `git merge-base --is-ancestor` against
   `main` — because a published tag can no longer be corrected. The tag ruleset
   keeps its signing rule as a second layer, and what that rule actually checks
   is measured rather than assumed (`DRS-wtmjx7`): a rule that looks like
   protection and is not is worse than no rule, so it stays only if it is
   something.
5. The annotated tag message carries the release note's headline, so `git tag
   -n` is a table of contents.

### Identity of a copy

6. `drs.py --version` prints two lines: the release, then the identity hash. A
   copy installed by clone-and-copy cannot know its own tag, and this is how it
   answers anyway.
7. The release comes from `VERSION`, which lives inside the skill because a
   copied install must still find it. It is committed before the tag and CI
   asserts it equals the tag: a baked version would be a second copy that can
   drift, and an asserted one cannot disagree in silence. Before the first
   release it reads `unreleased`.
8. The hash covers the **normative surface**, by one test: every file whose
   change could change whether an existing record passes `check` — `SKILL.md`,
   `assets/template`, `scripts/drs.py`. `references/` is depth for drafting,
   `VERSION` is release metadata, and the tests live outside the skill; none of
   them can change a finding, so none of them is in the hash.
9. `check` prints the same identity in its summary line, so an adopter's CI log
   records which rules ran without anyone remembering to ask, and each release
   note ends with the hash it was cut at, so a hash maps back to a release.

## Consequences

- A release with no rule change keeps its predecessor's hash, which is the
  point: the two facts are independent and are reported independently.
- `VERSION`, the tag, and the changelog entry are three things that must agree
  at release time, and CI is where they are made to. This is a release
  *check*, not a release *build*: the artifact remains the file tree at the
  tag, and nothing is inserted into it.
- Immutable tags are a cost when a release is genuinely wrong: the repair is a
  new release, which is more work than amending a tag and much cheaper for
  everyone downstream.
- The tag ruleset does not exist yet, and until it does this record's
  immutability clause is a promise rather than a construction — the weaker
  thing by this repository's own standard. Applying it is tracked
  (`DRS-qpggv3`) and belongs before the first tag, not with it.
- Both checks sit in the release procedure and in the release job, not in the
  path of the push: someone can still push a tag and skip them. That is weaker
  than an enforced gate, and it is stated rather than papered over. Closing it
  means pushing tags only from a workflow that verifies first, which is a change
  to the release mechanism and not to this decision.
- A tag object's message is unattested. Immutability freezes it and it says no
  more than the changelog, so nothing should be read into it beyond "this is
  what was cut" — but nobody signed it.
- The commit half leans on a property this decision cannot check by itself:
  that a commit on `main` is signed *because the branch ruleset refuses
  anything else*. The release check verifies the commit's signature directly, so
  the two agree independently, and whether the ruleset really refuses an
  unsigned push is measured in the same experiment as the tag ruleset
  (`DRS-wtmjx7`).
- The identity hash will still change for wording edits to `SKILL.md`. That is
  correct for "which rules am I running" and wrong for "which release am I
  running", and the two lines exist precisely so neither has to be the other.
- Nothing here says whether the audit is a gate an adopter's CI should enforce.
  That is a separate question and is tracked separately; this record only makes
  the tool's identity attributable.

## Alternatives Considered

### Semantic versioning, with major meaning breaking

The conventional answer, and it would let an adopter tell at a glance whether
an upgrade is safe. It loses because the number is a promise made by a human at
release time, and this protocol's own evidence shows how easily that promise
misleads: a change that left the audit byte-identical across three corpora was
semantically breaking, and no version number could have carried that. The
changelog can, and the compatibility corpus can catch the dialect half.

### `v`-prefixed date tags (`v2026-12-10`)

Widely used, sorts the same, and looks like other releases. It loses because
the `v` carries no information: it is not a version, it is a marker that a
version would follow, and in a repository that does not have versions it is
noise in every pin an adopter writes.

### `git describe` at runtime instead of `VERSION`

No file to keep in sync, and the answer is always exactly right *in a
checkout*. It loses because install-by-copy is the supported path now: an
installed skill has no `.git`, so the tool would report nothing at exactly the
moment it is asked.

### Adopters keep pinning the hash

No releases to cut, nothing to enforce. It loses because the hash is
deliberately coarse in one direction and precise in another — it moves when
wording moves, and it does not name a release — so a pin in prose goes stale
without anything noticing, which is what prompted this record.

### A `package.json` version, or any second stored version

Useful if the artifact is ever packaged. It loses for now because it is a
second truth for no benefit while nothing is packaged; if packaging arrives,
CI asserts that its version matches the tag, the same way `VERSION` is
asserted.

### Do Nothing

No tags, so nothing to pin; adopters keep writing content hashes into record
prose by hand. A hash names neither a release nor a rule set, and each edit to
a sentence makes every existing pin a statement about a file that no longer
exists.

## References

- `DR-0003` — why the repository exists to have releases at all.
- `CHANGELOG.md` — the form a release note takes, and the reason a green audit
  is not a compatibility signal.
- [`SKILL.md`](../../decisions/SKILL.md) — *Tooling*, where the tool's identity
  is described to an adopter.
- [`scripts/release`](../../scripts/release) — the procedure, executable: the
  checks above, in the order they have to happen.
- `DRS-umlcjc` — the epic carrying the first tag.
