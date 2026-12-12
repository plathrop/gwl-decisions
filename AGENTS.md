# Agents

This repository ships the `decisions` skill — a protocol for decision records,
plus the checker that keeps a corpus honest — and keeps its own records with it.

Read these three things before changing anything here: this file,
[`decisions/SKILL.md`](decisions/SKILL.md) (the protocol, which binds you), and
[`docs/decisions/README.md`](docs/decisions/README.md) (what this repository has
already decided).

## Layout

| Path              | What it is                                                             |
| ----------------- | ---------------------------------------------------------------------- |
| `decisions/`      | The skill. The installed artifact. Nothing else belongs in it.         |
| `docs/decisions/` | This repository's record corpus, at the path the protocol defaults to. |
| `tests/`          | The tool's suite, outside the skill so the artifact ships no tests.    |
| `scripts/`        | Repository tooling: the release procedure (`mise run release:*`).      |
| `.github/`        | The workflow that publishes a release, and the signing keys allowed.   |
| `dist/`           | Where `release:build` renders the asset. Never committed.              |
| `EVIDENCE.md`     | Measurements and incidents, dated and kept as written.                 |
| `CHANGELOG.md`    | What each release changed for an adopter.                              |

Two directories are named "decisions" and they are not interchangeable: you
**install** `decisions/`, and you **read** `docs/decisions/`.

## Where text goes

Decided in [DR-0002](docs/decisions/); apply it as a rule:

- **`decisions/SKILL.md`** — the normative protocol: what an agent must get
  right when it acts. It states the rule and names the rejected alternative in
  one line. It does not argue.
- **`docs/decisions/DR-*.md`** — a decision: what was decided, what lost, and
  why. The argument lives here.
- **`EVIDENCE.md`** — what was measured or observed, with method and date.
  Never what to do about it; that is a record.
- **`CHANGELOG.md`** — what a release changed *for an adopter*, including the
  changes a green audit cannot see.
- **`decisions/references/`** — depth for doing the work: worked examples,
  format notes. Loaded on demand; never the authority.

When two of these disagree about the protocol, `SKILL.md` wins and the record
is superseded — never edited to match.

## Authoring the skill

- **No personal facts in `SKILL.md`.** No names, hosts, or personal paths: the
  skill is published for anyone. Setup values belong in its `README.md` as
  configuration, never in the protocol as facts.
- **Stay harness-agnostic.** `SKILL.md` must load and make sense in any agent
  framework that supports skills. Harness-specific install recipes go in the
  root `README.md`.
- **`assets/` is tooling input, not prose.** `assets/template` is copied
  verbatim by `drs.py new`, which is why it carries no `.md` extension: a
  markdown formatter rewrites its `{{placeholder}}` substitutions, and `new`
  would silently stop substituting while the audit stayed green.
- **Never suppress the formatter to make a record pass** — no
  `dprint-ignore-file`, no exclusion, no "turn it off for this file". If
  formatting and validity disagree, the tool is wrong; fix the tool.

## Records

The obligations in `decisions/SKILL.md` bind agents here. The mechanical ones:

- `drs.py check --strict` passes before a record is merged.
- `drs.py index` runs in the same commit as the record it describes; a stale
  index is an error. Regenerate *before* formatting, then run `dprint fmt`:
  `index` writes its own table padding, and `check` compares the index by
  content, so the formatter's padding is not staleness.
- `reviewers` is filled by the ratifier, in the pull request, before the merge.
  Leave it empty and let the audit fail — that failure is the reminder.
- Name the record you are following by id in the commit subject (`DR-0007: …`)
  when a change implements or cites one.
- Never rewrite a body to match what was built. Amend or supersede, with the
  justifying record, in the same change.

## Toolchain

- `mise` provides Python and dprint (`mise exec -- <cmd>` if your shell is not
  already activated).
- `python3 -m unittest discover -s tests` — the unit suite.
- `bash tests/roundtrip.sh` — generates a corpus, formats it with this
  repository's dprint config, and requires the audit to pass. It is the only
  place a real formatter meets the tool, so it must keep asserting that the
  formatter actually rewrote something.
- `bash tests/release.sh` — the release procedure against a throwaway origin,
  with its own signing key: the happy path and every refusal that matters. It
  is why `scripts/release.py` can be trusted before the first real tag.
- `bash tests/adopter.sh [tag]` — the adopter's path against a *published*
  release: download, checksum, extract, run the tool from the installed copy,
  scaffold and audit a corpus it has never seen, and compare the file with the
  tag. It needs the network, so it is not part of `mise run check`; CI runs it in
  the `adopter` job, and the `Release` workflow runs it after publishing. Before
  the first release that carries an asset it says `skipped` and exits 0.
- `dprint check` — formatting.
- Any code change comes with a test. A bug fix comes with the test that
  reproduces it.

## Releases

Tags are `YYYY-MM-DD`, suffixed `a`–`z` for a second release in one day; they
are annotated and immutable, and the commit they point at must be signed and on
`main` (DR-0004). `release:tag` signs the tag as well. DR-0004 does not require
that — the release rests on the commit signature and the frozen ref — but a forge
shows an unsigned tag as `Unverified`, and that is not a badge to put on a
release. `release:verify` reports a missing signature and does not refuse it.

The procedure is executable, and it refuses rather than guesses:

```bash
mise run release:prepare 2026-12-10     # bumps VERSION, opens a CHANGELOG section
#   ... write the entry (it ends with the identity hash), commit, land on main
mise run release:preflight              # everything that must be true before a tag
mise run release:tag "the headline"     # annotated tag, message = the headline
mise run release:push                   # push, then confirm what origin has
```

The tag push is the publish. `.github/workflows/release.yml` verifies the tag
again, renders the asset, attests its provenance, creates the release as a draft,
attaches `dist/decisions-<tag>.tar.gz` and `dist/SHA256SUMS`, publishes it, and
then runs `tests/adopter.sh` against what it published. A release is published
once: release immutability makes an asset final, so a re-run refuses instead of
half-publishing. `mise run release:build <tag>` renders the asset locally into
`dist/` without publishing, which is what a reviewer inspects before a tag is
cut.

`release:preflight` is the one that matters and it will tell you why it failed:
clean tree, on `main`, `HEAD` equal to `origin/main`, a `VERSION` shaped like a
release date and not older than the last one, a `CHANGELOG.md` section for it, a
signed `HEAD` against `.github/allowed_signers`, and no existing tag.
Verification happens *before* the tag is pushed because a pushed tag can no
longer be corrected — not pushed and then checked. Do not move or re-cut a
pushed tag either; a release that is wrong is followed by another release.

The tag-level assertions live in one function: `release:push` runs it before
publishing, `release:verify <tag>` runs it on a tag that exists, and CI's release
job runs exactly that rather than restating it, so the detector cannot drift from
the procedure. `scripts/release.py` holds both; it is Python because the
procedure is argument validation and string shapes around git, and the pure
parts are unit-tested in `tests/test_release.py`.

The asset has the same pair, and for the same reason. `release:build <tag>`
renders `decisions/` at the tag into `dist/` — deterministically, including its
file modes, which is what makes a published checksum mean something (`DR-0006`,
and the measurements in `EVIDENCE.md`). `release:verify-asset <tag> <file>`
re-derives the tree from the tag and compares path, executable bit and content.
It does not compare the archive's bytes: tar and gzip versions disagree about
headers, and a check that only passes on the archiver that produced the file fails
on an adopter's machine for a reason unrelated to the release.

Git workflow (worktrees, the local fast-forward merge protocol, signing) is
governed by the user's global agent instructions, not restated here.
