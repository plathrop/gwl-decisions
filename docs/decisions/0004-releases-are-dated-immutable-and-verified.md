---
id: "DR-0004"
title: "Releases are dated, immutable, and verified"
summary: "Adopters pin dated immutable tags; the tagged commit must be signed and on main, checked before the tag is pushed."
date: "2026-12-10"
authors: ["deepseek-v4.1-flash"]
reviewers: ["Grey Lathrop"]
status:
  state: "Amended"
  by: "DR-0006"
  date: "2026-12-12"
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

**A release is a dated, immutable tag whose commit came through `main` signed.
An adopter pins the tag; the tool reports the release and a hash of its
normative surface.**

### Releases

1. Tags are dates: `YYYY-MM-DD`, with a trailing letter `a`–`z` for additional
   releases in the same day. No `v` prefix, and no semantic version. The tag
   names a revision; `CHANGELOG.md` carries what it means. A number is a proxy
   for the tag, the changelog, and a compatibility corpus, and it can be bumped
   with none of the three true.
2. The date is the release date, not the commit date, so a tag cut a day after
   the work does not lie about when the work was released.
3. Tags are **annotated and immutable**. Immutability is a repository rule and
   not a promise, so it is stated as what the repository must enforce: a tag
   ruleset refusing deletion and refusing updates, applied before the first tag
   exists, because a rule that arrives after the first tag is a rule with a
   privileged exception. Refusing *updates* is the part that makes it true: a
   non-fast-forward rule still allows a tag to be moved forward to a descendant,
   and `EVIDENCE.md` records the measurement. A release that is wrong is followed
   by another release; it is never re-cut, and adopters never have to wonder
   whether a tag they pinned still names what it named.
4. Tags are **annotated and not required to be signed**. A release rests on two
   properties instead: the tag is immutable, and the tagged commit came through
   `main` — signed, and an ancestor of it. Both are asserted before the tag is
   pushed, because a published tag can no longer be corrected. A tag ruleset's
   signing rule was measured rather than assumed, and it checks nothing: on a tag
   target it accepted unsigned annotated tags on signed and on unsigned commits
   alike (`EVIDENCE.md`), so it is not applied. A rule that looks like protection
   and is not is worse than no rule.
5. The annotated tag message carries the release note's headline, so `git tag
   -n` is a table of contents.
6. **A release publishes the tag, and one rendering of it.** *(Amended by
   `DR-0006`, 2026-12-12. As decided, this clause read: a release publishes the
   tag and nothing else — no release object, no packaged artifact, no installer —
   with distribution left undecided by `DR-0003`.)* The release carries a tarball
   of the skill tree at the tag, a `SHA256SUMS` and a build provenance
   attestation. The tag stays the authority: the file is re-derivable from it and
   `release:verify-asset` proves a given file is that tree, so the asset earns no
   trust of its own. Adoption modes, the support window and the treatment of
   forks are `DR-0006`'s.

### Identity of a copy

7. `drs.py --version` prints two lines: the release, then the identity hash. A
   copy installed by clone-and-copy cannot know its own tag, and this is how it
   answers anyway.
8. The release comes from `VERSION`, which lives inside the skill because a
   copied install must still find it. It is committed before the tag and CI
   asserts it equals the tag: a baked version would be a second copy that can
   drift, and an asserted one cannot disagree in silence. Before the first
   release it reads `unreleased`.
9. The hash covers the **normative surface**: the files that together are the
   protocol an adopter runs — `SKILL.md`, `assets/template`, `scripts/drs.py`.
   It is deliberately not everything under `decisions/`: `references/` is depth
   for drafting, `VERSION` is release metadata, and the tests live outside the
   skill; changing any of them cannot make an existing record pass or fail
   differently.
10. `check` prints the same identity in its summary line, so an adopter's CI
    log records which rules ran without anyone remembering to ask, and each
    release note ends with the hash it was cut at, so a hash maps back to a
    release.

## Consequences

- A release with no rule change keeps its predecessor's hash, which is the
  point: the two facts are independent and are reported independently.
- `VERSION`, the tag, and the changelog entry are three things that must agree
  at release time, and CI is where they are made to. This is a release
  *check*, not a release *build*: nothing is inserted into the file tree at the
  tag. *(Amended by `DR-0006`: a release also carries a rendering of that tree,
  made from the tag by `build` and verified against it by `verify-asset`. The
  check half is unchanged — the rendering is compared with the tree, never folded
  into it.)*
- Nothing but a ref is published, so a consumer that cannot clone has to be
  handed a URL. That is a real limitation, and it belongs to the distribution
  question rather than to this record, which does not pretend it is solved.
  *(Amended by `DR-0006`: distribution is decided, and a release publishes a
  rendering of the tag alongside it. A consumer that cannot clone has a file to
  fetch, and the limitation this bullet named is closed.)*
- Immutable tags are a cost when a release is genuinely wrong: the repair is a
  new release, which is more work than amending a tag and much cheaper for
  everyone downstream.
- The tag ruleset was applied on 2026-12-10, before the first tag: target `tag`,
  `~ALL`, no bypass actors, rules `deletion` and `update`. Both rules were
  measured on this repository before it was applied, and both refuse what they
  are meant to (`EVIDENCE.md`), so the immutability clause is a construction
  rather than a promise by the time this record is ratified.
- The assertions sit in the procedure, in one function: the release job runs it
  on a published tag rather than restating it, and `push` runs the same function
  before publishing, so a tag that fails verification is never published in the
  first place. Someone can still push a tag by hand and skip all of it, though:
  that is weaker than an enforced gate, and it is stated rather than papered
  over. Closing it means refusing tag pushes made outside the workflow, which is
  a change to the release mechanism and not to this decision.
- A tag object's message is unattested. Immutability freezes it and it says no
  more than the changelog, so nothing should be read into it beyond "this is
  what was cut" — but nobody signed it.
- The commit half leans on a property this decision cannot check by itself: that
  a commit on `main` is signed *because the branch ruleset refuses anything
  else*. It was measured on 2026-12-10 in a throwaway repository carrying the
  same ruleset: an unsigned push is refused, a signed one accepted, a rewind
  refused, and a merge commit refused (`EVIDENCE.md`). The release check verifies
  the commit's signature directly anyway, so the two agree independently.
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

### Tags are signed by the releaser

The position this record replaced, and the one the repository's own README
stated: an annotated tag carries a signature, so `git verify-tag` proves that
whoever cut the release was the person named on it.

It loses because a tag signature attests a tag object whose only content is a
message, while the commit signature already attests the code and immutability
freezes the pin: signing the tag adds ceremony without adding a property. It
also invites the two guarantees to be confused — immutability is a repository
rule, provenance is a signature on the commit — and a tag signing requirement is
exactly the kind of rule that can look like protection while checking nothing
(`DRS-wtmjx7`).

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
- [`scripts/release.py`](../../scripts/release.py) — the procedure, executable:
  the checks above, in the order they have to happen, and again after the fact
  through `verify`.
- [`EVIDENCE.md`](../../EVIDENCE.md) — the ruleset measurement this record cites
  rather than restates.
- `DRS-umlcjc` — the epic carrying the first tag.
