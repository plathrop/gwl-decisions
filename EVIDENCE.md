# Evidence

**Measurements, incidents, and the reasoning behind rules as it stood at the
time — kept as written.** A decision lives in [`docs/decisions/`](docs/decisions/);
this file holds what a record cites rather than restates.

## How to write here

- **What we observed, how, and when.** A measurement names its method and its
  result: which corpora, what the audit said, which date.
- **Not what to do about it.** That is a record. An entry that starts arguing
  for a change belongs in `drs.py new`, and leaving it here is how a second
  authority grows.
- **Entries are never rewritten.** An entry that turns out wrong gets an
  editor's note at the top pointing at the record that superseded it. The value
  is that it is dated evidence of what was believed at a moment.
- **Records cite entries; they do not copy their numbers.** A copied
  measurement drifts from the one that can be checked.

## Since the split

### 2026-12-10 — which rulesets this repository carries

Method: `gh api repos/plathrop/gwl-decisions/rulesets`, then the individual
ruleset endpoint for each result, against the repository as it stood on
2026-12-10; `git ls-remote --tags origin` for the tag question.

Result: one ruleset, `main protection`, target `branch`, enforcement `active`,
no bypass actors, with four rules — `deletion`, `non_fast_forward`,
`required_signatures`, `required_linear_history`. **No ruleset targets tags**,
and `origin` carries no tags at all.

Not measured, and not the same question: whether `required_signatures` actually
refuses an unsigned commit pushed to `main` (the API reports the rule, not its
effect), and what a `required_signatures` rule means on a tag ref, where the ref
points at an annotated tag object rather than at the commit.

### 2026-12-10 — what a tag ruleset actually does

Method: temporary rulesets on this repository, `target: tag`,
`conditions.ref_name` `include: ["~ALL"]`, `exclude: []`, no bypass actors,
applied one at a time; tags were created, moved and deleted with `git push
--force` against `origin`. Every ruleset and tag was removed afterwards and the
ruleset list confirmed to be back to `main protection`, with no tags.

- `deletion` — a tag delete is refused: `push declined due to repository rule
  violations`.
- `non_fast_forward` — moving a tag to an **earlier, non-descendant** commit is
  refused; moving it **forward to a descendant** is accepted; replacing the tag
  object at the same commit, which rewrites the tag message, is accepted.
- `update` — **any** update to an existing tag is refused, including the
  fast-forward move `non_fast_forward` allowed, while creating a new tag is
  still accepted.
- `required_signatures` — accepted by the API on a tag target, and nothing was
  observed to be enforced: an unsigned annotated tag pushed successfully on a
  signed commit and on an unsigned one.

What the record needs — deletion refused, and updates refused — is delivered by
`deletion` and `update`. `non_fast_forward` alone refuses only non-descendant
moves, so a tag can still be moved forward under it.

### 2026-12-10 — what the branch ruleset actually does

Method: a throwaway private repository, `gwl-decisions-ruleset-probe`, carrying a
ruleset replicating this repository's `main protection` exactly — target
`branch`, `conditions.ref_name` `include: ["~DEFAULT_BRANCH"]`, `exclude: []`,
no bypass actors, rules `deletion`, `non_fast_forward`, `required_signatures`,
`required_linear_history`. Commits were made with SSH signing configured and
pushed to `main`; every operation was checked against `git ls-remote`.

- An **unsigned** commit pushed to `main` is refused: `GH013: Repository rule
  violations found for refs/heads/main`.
- A **signed** commit is accepted, so the rule is not refusing pushes wholesale.
- A **rewind** of `main` to an earlier commit is refused, same `GH013`.
- A **merge commit** with two parents, both signed, is refused, same `GH013`:
  that is `required_linear_history`.
- Deleting `main` is refused, but the message is `refusing to delete the current
  branch`, and it is refused identically with **no ruleset applied at all**. That
  is GitHub's own default-branch protection, so this experiment does not
  attribute it to the `deletion` rule; on a branch ruleset targeting the default
  branch, the rule adds nothing, and on a tag ruleset it is the rule that matters.

### 2026-12-10 — the first release's CI verification failed, and why

The `release` job's first run, on tag `2026-12-10`, failed at
`git fetch --quiet --tags origin` with no message. It failed identically on a
rerun, so it was not transient.

Cause, read from the job's own checkout log and reproduced locally:
`actions/checkout` fetches a tag build twice — once with
`+refs/tags/*:refs/tags/*`, then again with `+<sha>:refs/tags/<tag>` — and the
second force-points the local tag at the **commit**. The published ref is the
annotated tag object; the local one is lightweight. A plain `git fetch --tags`
refuses to correct that (`would clobber existing tag`) and exits 1, and
`--quiet` suppresses that line completely, so the tool could only report that
the command had failed. Until the ref is corrected, `git cat-file -t <tag>`
answers `commit`, so the annotated-tag assertion would have failed as well.

Measured fix: `git fetch --force --tags origin` updates the ref back to the
remote's tag object and exits 0, and the tool's `verify` then passes all six
assertions against the published tag in a checkout carrying the same shape.

The release itself was verified before it was published — `release:push` ran the
same assertions, all green — so this was a defect in the detector, not in the
release.

### 2026-12-12 — what `git archive` makes reproducible, and what it does not

Measured while adding a published asset (`DR-0006`), git 2.56.1, Fedora 43. Two
invocations that look equivalent are not, and the difference decides whether a
published checksum means anything.

**A tree is not a commit.** `git archive --format=tar.gz --prefix=decisions/
2026-12-10a:decisions` produced three different checksums a second apart:

```
a0dcd9d930d911d272a5df4cfd476278d6e4ee881e64b36553a488cd534c6d8c
09a8a6956294c7e87ee0b121fd473783c874691371442fd0b34414a691df7db4
dd7541e4ea3614dcd50b1b9d1a3f7a100b79975b95bdcbef6ba5c61e11cad3f7
```

A tree object carries no commit timestamp, so git stamps every entry with the
current time; `tar tvf` shows that time, not `2026-12-10 17:13`. The variance is
in the **tar layer**, not in gzip: the same command with `--format=tar` produced
three different values over three runs two seconds apart (`f6c780c4…`,
`9ffac1ad…`, `eaa82072…`), while `gzip -n -9` over a fixed input file was
identical on every run (`9ad821d1…`).

`SOURCE_DATE_EPOCH` does not fix it. With `SOURCE_DATE_EPOCH=1796940809` — the
tagged commit's own timestamp — three more runs produced three more values
(`bc53eb80…`, `0a87a218…`, `284df69d…`), and the headers still showed the current
time.

**A commit with a pathspec is stable.** `git archive --format=tar 2026-12-10a
decisions`, three runs two seconds apart:

```
1cf00f4b60c99288ace5d68837730b587240fd7e5c54df9462a350ea3501332c
1cf00f4b60c99288ace5d68837730b587240fd7e5c54df9462a350ea3501332c
1cf00f4b60c99288ace5d68837730b587240fd7e5c54df9462a350ea3501332c
```

The headers show the commit time (`2026-12-10 17:13`). So the earlier reading —
that `git archive` cannot be reproducible at all — was wrong: it is reproducible
per invocation shape, and the tree form is the one that is not.

**But the modes follow an ambient config, not the tag.** The same stable
invocation, under two values of `git config tar.umask`:

```
tar.umask = 002   1cf00f4b60c99…   drwxrwxr-x, -rw-rw-r--   (0775, 0664)
tar.umask = 077   c148b7333990b…   drwx------, -rw-------   (0700, 0600)
```

The process umask is not the variable — `tar.umask` is. So a published archive
built by `git archive` is a function of the builder's git configuration, and two
machines rendering the same tag publish different checksums for the same tree.

**What `scripts/release.py build` renders instead**, for tag `2026-12-10a`, three
times — a second apart, and once with `git config tar.umask 077` set:

```
e7a62f7b127733327def7bff44e9b4b7fb2e84a268e7c5bb20971167b8a80756   (all three)
```

Entries sorted, every mtime the tagged commit's, ownership `0/0` with no names,
modes normalized to `0755` for directories and executables and `0644` otherwise,
gzip header timestamp zero. The modes in the rendered archive read `drwxr-xr-x`
and `-rw-r--r--` under either setting.

## Before this repository kept records

Everything below this line was written for the `decisions` skill while it lived
inside `gwl-agent-skills`, before this repository existed and before it kept
records of its own. It is the argument for the rules as they stood then. Where
a rule has since moved, the record that moved it is authoritative and this text
is not — do not update it, and do not read it as a second opinion.

## Why these choices, with the evidence

The protocol was mined from three repositories that had each invented a
decision-record practice, and each of which exposed a different defect.

This section is a dated narrative, kept as written: entries are appended with
the date the decision was made, and an entry that turns out wrong gets an
editor's note rather than a rewrite. Entries written before 2026-11-26 carry
no date — they were recorded as lessons rather than as events, and their dates
are not recoverable from the text.

**Front matter instead of a status line in the body.** One of the three wrote
`**Status:** Accepted` in the prose. A record declared superseded by a later
record still said `Accepted` three weeks later, because nothing forced the
older file to be revisited. Prose pointers in one direction rot; a field is
checkable in both directions.

**Sequential ids instead of date prefixes.** A third practice named records
`YYYY-MM-DD-slug.md`. That made the date the only handle — too long to cite
inline, so nobody cited it — and it could not order two records written the
same day, which is exactly the shape of a quick correction. It also produced
two same-titled records five days apart with nothing in the filenames to say
which replaced which.

**`Draft` with named promotion criteria.** A practice that only had
`Accepted` forced every decision made before reality tested it to overclaim.
`Draft` plus observable criteria (and, where a tracker exists, a tracked item
for the promotion work) makes provisional decisions honest and keeps them from
becoming permanent by inattention.

*Editor's note (2026-11-26): the criteria half did not survive. `Draft` alone
fixed the overclaiming it was written for; the required section made the audit
certify criteria it had never read, and in use it meant "the pull request is
reviewed". See the end of this section.*

**The bidirectional edge, scoped to supersession.** Requiring every
`status.by` to mirror into a `supersedes` rejects correctly amended and
deprecated records — those are not replacements. Only supersession has two
ends.

**No amendment log in the file.** Two of the three practices appended dated
amendment sections, which makes the current decision a fold over sections with
no merge discipline. Git already holds that history; the `status.by` pointer
names the record that justifies the current state.

**The index is checked by content, not by bytes.** The first real corpus found
this before it had a record in it. A byte-identical comparison looks like the
strictest possible staleness check and is actually unworkable: `drs.py index`
writes plain tables, the repository's formatter aligns them, and the two then
fail each other in a loop — regenerate and the formatter complains, format and
the audit reports a stale index. Whichever runs last is "wrong". The contract
was the bug: a generated file that must also be pleasant for a human to read
cannot be byte-identical to its generator's output. `check` now reads the
tables back and compares what each row *says* — the record exists, the decision
matches, the state is current, the link resolves — so a formatted index is
still a valid one, and a genuinely stale row still fails with the field named.

That fix had a second lesson in it, found by review of the fix rather than by
use. The content comparison folded the page into a dictionary of cells, and a
dictionary cannot hold what a reader sees *outside* a cell: which section a row
sits under, whether the record appears twice, or whether the file is even the
generator's. All three are content, all three became invisible, and the shape of
the bug was the same each time — a parse that describes the cells instead of the
document. The check now returns rows in file order with their section, refuses
to guess at a markerless file, and reports any text below the marker that the
next regeneration would delete. A later round closed the same gap twice more,
both cheaply: pipes in a legacy filename are escaped in the link target, and a
title or summary with surrounding whitespace is rejected at the record
boundary, because a table cell can carry neither.

**The index carries dates, because ids are allocation order.** The second
adoption found this: a reconstructed record took the next free id while keeping
its original decision date, so it sorted between two later decisions with
nothing on the page to explain why. Sorting by date instead of id was the
alternative, and worse — ids are the handle people search for. One column keeps
both readable.

**The dialect accepts formatter output, not just hand-written input.** The
first full adoption found this the hard way: a record with seventeen
`legacy_bodies` ids gets its list wrapped by any YAML formatter, and a dialect
that accepted only a single-line flow sequence turned one formatting pass into
seventy errors — with the tempting "fix" being a `dprint-ignore-file` marker on
the most important record in the repository. Sequences are now accepted in every
shape a formatter emits: flow, wrapped flow with a trailing comma, and block.
The rule that came with it is in `SKILL.md`: never suppress the formatter to make
a record pass.

**Standard library only, and no YAML parser.** A skill is adopted by copying a
directory into an agent's skill tree, so a dependency the host must install
makes the tool unusable in exactly the environments the skill exists to serve —
that is the same "zero configuration" argument the record format's own
predecessors made for repo-local tools. The cost is a hand-written parser for a
small dialect, which turns out to be a benefit: the format is small *because* it
is checkable, and anything outside it is rejected by line number rather than
silently misread.

**Adoption by retrofit, never by copying.** "Create a new record per still-live
decision and supersede the old one" is the tempting migration, and it is wrong
twice: the decision did not change, so the supersession edge is a lie in the
one place the corpus keeps its memory of *why* things changed; and it dates
every record to the migration. Retrofit front matter into the existing files
and leave the bodies alone.

**Legacy exemptions by id, not filename.** Adoption mints ids for every record
— which is what finally gives a `2026-09-09-python-environment.md` a citable
handle — so the exemption list has a uniform key even where the filenames
never did. A filename-keyed list would silently un-exempt records the day
someone renames them.

**No decision records in this repository (2026-11-26).** Two protocol
questions — whether `Draft` means unratified or unproven, and whether an
adopter can run the audit in CI when the tool is never vendored — had reached
the point where their reasoning needed a home, and both were written up asking
for a decision record, which this repository has nowhere to put. So we
considered adopting the format this skill defines, and declined.

Two arguments decided it. `SKILL.md` is the artifact an adopter actually
loads, so a records directory here is invisible to the reader the rationale
was for; and this repository has no review tradition, so a record's
`reviewers` field could only ever be satisfied by a maintainer ratifying their
own decision — which would have meant committing the corpus to one reading of
`Draft` *before* the `Draft` question was settled. The second is the sharper
of the two: adopting would have answered one of the open questions by
accident.

What was rejected is worth naming, because it is a legitimate use of the
format: a small corpus scoped to protocol decisions that bind adopters — three
or four records, not a habit — which would have given adopters a citable
handle for the reasoning instead of a URL pointing into this repository. What
replaced it is the arrangement `AGENTS.md` now states: rules in `SKILL.md`
that name their rejected option in a line, the argument here, and the work in
the tracker.

**`Draft` means ratified-but-unproven, and nobody signs it for you
(2026-11-26).** The state was defined twice — the lifecycle table read it as a
decision reality had not tested yet, the front-matter table as one nobody had
ratified — so every draft had to satisfy both at once, which is
unsatisfiable: a record awaiting review cannot name observable criteria about
how reality will behave. Three adopters resolved it three ways locally, and
the only Drafts that ever existed were bootstrap artifacts that should not
have landed. One reading now stands: `Draft` is ratified and unproven;
`reviewers` is required on every committed record; an unratified record lives
in the pull request, so merging it is the ratification.

What was rejected: a second state, `Provisional`, for the
ratified-but-unproven case, which would have kept both readings true. It loses
on evidence — no adopter has ever used the state it would add — and on its one
advantage: the only thing it buys is that the corpus may hold a record nobody
ratified, which is the thing the protocol is trying to keep out.

The second half of the decision is that `reviewers` records **who signed, not
that review happened**. A maintainer may ratify their own record. The earlier
position here was that a repository where nothing gets ratified does not need
records; the correction is that a solo repository ratifies with one signature,
which is a weaker claim but a true one, and worth having on the record.

**No promotion section (2026-11-26).** `## Promotion` was required on every
`Draft`, and the requirement could only ever be checked as far as a heading:
`check` can see `## Promotion` and cannot see whether the criteria beneath it
are observable, so the audit was certifying precisely the thing its own
doctrine says a check must never guess at. The reading that made it mean "the
pull request is reviewed" came from reasoning *about* the requirement —
gwl-systems' losing alternative, flint's two-kinds reconciliation — never from
content.

Not one was ever written: across three adoptions and 29 records there is no
`## Promotion` section anywhere. That is evidence of **non-use, not of
failure** — neither adopting corpus holds a `Draft` record at all, so there was
no draft to write one for — and the case for removal does not lean on it. What
the count shows is that a required section bought nothing; what the reasoning
shows is what it degenerated into once anyone thought about it.

The risk it was meant to prevent — a provisional decision becoming permanent by
inattention — is real, and its answer is the one the protocol already uses
elsewhere: say what would settle the decision where the decision is stated, and
put the follow-up in the tracker if there is one.

What was rejected: the two repairs that would have kept the section — making it
optional on `Draft`, or keeping it required and having `check` verify only that
the heading exists. Both keep the audit asserting what it cannot know, and the
second is what was actually shipping. A record written while the section existed
keeps it; an extra heading is not a finding.

**Supersession is a relation, not a function (2026-11-27).** `status.by` was a
single id, and the audit enforced the supersession edge as an equality in both
directions, so replacement was a function: many records could become one —
`supersedes` was already a list — but one could never become several. The gap
opened where two features meet. Adoption freezes legacy bodies, so a legacy
record that decides three things cannot be pre-emptively split; when two of its
clauses reverse and one survives, the only legal move was a single successor
absorbing all three, which re-creates the multi-decision record the protocol
forbids and repeats the restatement at the next reversal.

`status.by` now takes a single id or a sequence, and only `Superseded` may name
more than one: a split is a supersession, not an amendment, and `Amended` and
`Deprecated` keep exactly one cause. The dialect change is a strict superset,
so no adopter's records moved and no index needed regenerating.

What was rejected, first: relaxing only the check, so that a successor need
merely be named by *some* record. It passes, and it is worse — the record that
needs the pointer keeps a single one, so half of a split's successors are
invisible to anyone who follows the edge, which is the failure the
bidirectional edge was introduced to prevent.

What was rejected, second: naming the successors in the index. The index has
never carried the supersession edge — a `Superseded` row says only
`Superseded`, and the reader opens the record — and a split leaves every
per-record invariant the index does check intact. A column would have been paid
for on every row to shorten four or five hops on a handful, so the split's
shape lives in front matter, where the reading protocol already sends you. The
one thing the index must keep doing is what it already does: list each of the
three records once, in the right section.

The obligation a split creates and no check can see: every clause of the old
Decision lands in exactly one successor, none dropped and none duplicated.
