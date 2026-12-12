# Changelog

What each release changed **for an adopter**. A green audit is not a
compatibility signal — a release can leave every finding byte-identical and
still change what the protocol means — so this file names the semantic change,
not the diff. The identity hash at the end of each entry is what
`drs.py --version` printed when the release was cut.

## 2026-12-10

The first release. Adopters of the skill as it stood inside `gwl-agent-skills`
are the audience, so this section is what changed *relative to that*, not a
summary of the repository.

- **`--version` now names the release and hashes the normative surface.**
  It printed a hash of `scripts/drs.py` alone, which under-identified the
  protocol (the prose moved while the script did not) and over-signalled
  unrelated edits. Nothing an existing record does changes; a pinned hash does.
- **`check` prints the same identity** in its summary line, so an adopter's CI
  log records which rules ran.
- **The scaffold template is `assets/template`, not `assets/template.md`.**
  A markdown formatter rewrote its `{{placeholder}}` substitutions, so `new`
  could stop substituting while the audit stayed green. `new` behaves the same;
  the file it copies is renamed.
- **Cross-checkout invocation is gone.** The skill now says to install it and
  run its tool from inside the repository being edited. Pointing one checkout's
  `drs.py` at another repository's records was never supported behaviour, and
  it made "which tool ran?" unanswerable.
- **The protocol now says what to pin.** Pin the release; the identity hash is
  for recognising an installed copy, not for pinning. A `drs.py` hash already
  recorded in an adopter's References stays as it is — it is evidence of what
  ran — and the release is what goes in new ones.
- **A release publishes the tag and nothing else.** No release object, no
  packaged artifact, no installer, so a pin is a git ref and upgrading is
  fetching a different one. A forge's per-tag archive is the forge's; whether
  anything more is needed is distribution, and is not decided here.
- **The argument behind the rules moved out of the skill's `README.md`** into
  this repository's records and `EVIDENCE.md`. Nothing about the format
  changed; the reasoning has a home that the protocol governs.
- **A record may only refer to what a reader can resolve.** A bare repository
  name, a tracker id from a ledger the reader cannot open, and an argument from
  a conversation nobody else witnessed are the same defect as a citation to a
  record that does not exist: the reader cannot check them. Link a repository
  unless it is being retired; say which ledger a tracker id belongs to; and if a
  discussion decided something, record the decision rather than citing the
  discussion.
- **Two tests for telling one decision from two.** "Different trigger,
  different addressee" separates decisions that share material and cite each
  other; the stand-alone diagnostic — one half meaningless alone, the other
  valid but incomplete — tells that apart from a single decision cut in half.
  With it comes the landing rule the first corpus needed: a record cannot cite
  an id that does not exist yet, and records that cite each other land together.

No format change: corpora that pass `check` under the previous revision pass
under this one.

Release identity: `da38be70fe96`.

## 2026-12-10a

A second release on the same day, and the second release ever. The change
is small; the point is that the machinery cut it.

- **Release tags are signed.** The release still rests on the commit signature
  and the frozen ref — a tag signature is not required — but a forge shows an
  unsigned tag as `Unverified`, so `release:tag` signs from here on. The
  `2026-12-10` tag predates this and cannot be re-signed; tags are immutable, and
  that is the trade the decision already made.

Release identity: `da38be70fe96`.

## 2026-12-12

A release now publishes a file, so an adopter who cannot clone has something to
install. No format change: a corpus that passes `check` under the previous
revision passes under this one.

- **A release carries `decisions-<tag>.tar.gz`**, `SHA256SUMS`, and a build
  provenance attestation. The tag stays the authority: the file is rendered from
  it by `scripts/release.py build`, and `verify-asset` re-derives the tree from
  the tag and compares. The rendering is deterministic, including its file modes,
  which `git archive` alone does not give (`EVIDENCE.md`).
- **Two adoption modes, and the protocol names no directory.** Fetched (download
  at check time, verify the checksum) and vendored (unpack into the repository
  and commit it). Both say *wherever your harness looks for skills*, because a
  harness's discovery rules must not decide the shape of a protocol meant for all
  of them. A repository that adopts may name its own directory.
- **Vendoring an unaltered extraction is supported; it is no longer prohibited.**
  The old rule — do not vendor a copy, a repo-local fork is a second
  implementation — was written when the tool could only be had by cloning a
  monorepo at an arbitrary commit, so any copy really was unversioned. Releases
  and the identity hash removed that premise. What is unsupported is a fork: a
  tree you edit is your own, and its output is not this protocol's.
- **Support window:** the last thirty days of releases, and never fewer than the
  last three regardless of age. Older releases stay fetchable — a tag is immutable
  and its asset with it — they are simply not supported. This is a support policy,
  not retention: nothing is deleted.
- **`2026-12-10` and `2026-12-10a` are deprecated releases.** Valid tags, signed
  commits, on `main`; no asset, no attestation, and release immutability was
  enabled after them.
- **`scripts/release.py` gained `build` and `verify-asset`**, and a `Release`
  workflow publishes on the tag and then runs the adopter's path against what it
  published. `tests/adopter.sh` is that path and runs on its own.

Release identity: `74af23fdd750`.

## 2026-12-12a

Higher-signal `drs.py check` output on retrofitted corpora with `legacy_bodies`.
No format change: corpora that pass `check` under the previous revision pass
under this one.

- **`drs.py check` separates `legacy_bodies` exemptions from warnings and groups them by deviation shape.**
  Legacy heading and filename exemptions now report under `legacy:` instead of
  `warning:`, are tallied beside the record count (`N record(s) (M exempted)`) —
  counting records actively exercising an exemption, not conforming records
  listed in `legacy_bodies` (which still trigger the `prune it` lint warning) —
  rather than in `warning(s)`, and collapse onto one line per shared deviation
  shape by default so actionable warnings are not buried on retrofitted corpora.
  Pass `--verbose` / `-v` to list each exempted record individually. Exit codes
  under default and `--strict` are unchanged; `unmanaged` files remain per-file.
- **`drs.py check` prints legacy summaries and warnings before errors** (flushing
  `stdout` before `stderr`), so failures sit directly above the summary line at
  the bottom of terminal and CI output.

Release identity: `1016958ec8c0`.

## 2026-12-12b

Opt-in cross-branch id collision detection for `drs.py check` (`DR-0007`). No
format change: corpora that pass `check` under the previous revision pass under
this one.

- **`drs.py check --ref <ref>` detects cross-branch id collisions.**
  Opt-in and repeatable (`check` stays hermetic by default). For every record id
  present in both the working tree and `<ref>`, `check` compares `(title, date)`
  and reports a `ref` warning when they name different decisions — promoted to
  an error under `--strict`. Skips silently when `git` is absent or the records
  directory is outside a git worktree; reports an error finding (without
  aborting the rest of the audit) when `git` is present and `<ref>` does not
  resolve. `SKILL.md` also notes the complementary habit: allocate ids as late
  as the work allows (`DR-0007`).

Release identity: `1205aba373b9`.

## Unreleased
