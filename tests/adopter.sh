#!/usr/bin/env bash
#
# An adopter, end to end, against a *published* release: fetch the asset the way
# the README says, verify it, install it where a harness looks for skills, and
# run the tool from there with no clone in the way. Then prove the file is the
# tree at its tag rather than whatever happened to be uploaded.
#
# This is the check the protocol could not previously make (DRS-tp184n,
# DRS-mldfrn): `drs.py` was never vendored, so an adopter's CI had nothing to
# run, and the distribution question was answered by assertion. Both modes are
# covered — the download is the fetched mode, and the extraction is the tree the
# vendored mode commits.
#
# The corpus it audits is built from scratch in a temporary directory, never
# this repository's own (`DR-0005`: `docs/decisions/` is not a fixture and no
# test may read it). That also exercises the scaffold template, which ships in
# the asset and which nothing else here tests.
#
# It is not part of `mise run check`: it needs a published release and the
# network, so it is run on purpose and by the release workflow after publishing.
#
# Usage: bash tests/adopter.sh [tag]
#   With no tag, the newest published release that carries an asset is used.
#   Before the first such release exists, it says so and exits 0.
set -euo pipefail

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

fail() {
    printf 'adopter test: FAIL: %s\n' "$1" >&2
    exit 1
}

# One API call, and no error swallowed: a failed listing must not become "there
# is nothing to adopt yet", which is the shape of a check that always passes.
slug="$(gh repo view --json nameWithOwner --jq .nameWithOwner)" ||
    fail "cannot resolve the repository; is gh authenticated?"

if [ "$#" -ge 1 ]; then
    tag="$1"
else
    tag="$(gh api "repos/$slug/releases?per_page=100" --jq '
        [ .[] | select(.draft | not) | . as $release
          | select($release.assets | map(.name) | index("decisions-\($release.tag_name).tar.gz"))
          | $release.tag_name ] | first // ""')" ||
        fail "cannot list releases; refusing to report a skip for a failed request"
    if [ -z "$tag" ]; then
        # Not a failure yet: the first release that carries an asset has not been
        # published. Saying so is the difference between a check that is skipped
        # and one that looks green.
        printf 'adopter test: skipped — no published release carries an asset yet\n'
        exit 0
    fi
fi

tag="$(printf '%s' "$tag" | tr -d '[:space:]')"
asset="decisions-$tag.tar.gz"
printf 'adopter test: %s\n' "$tag"

# 1. Fetch it the way the release notes say to.
gh release download "$tag" --repo "$slug" --dir "$tmp" \
    --pattern "$asset" --pattern SHA256SUMS ||
    fail "could not download $asset for $tag"

# 2. The checksum is what a person checks by hand, so it is what is checked here.
(cd "$tmp" && sha256sum --strict --check SHA256SUMS) >/dev/null ||
    fail "$asset does not match the published SHA256SUMS"

# 3. Install it where a harness looks: the artifact is the directory tree.
mkdir -p "$tmp/skills"
tar -xzf "$tmp/$asset" -C "$tmp/skills" || fail "$asset did not extract"
skills="$tmp/skills/decisions"
[ -f "$skills/SKILL.md" ] || fail "no decisions/SKILL.md in $asset"

# 4. Run it from the installed copy, with no checkout of this repository in play.
installed="$(python3 "$skills/scripts/drs.py" --version)"
version_line="${installed%%$'\n'*}"
[ "$version_line" = "drs $tag" ] ||
    fail "the installed copy reports '$version_line', not 'drs $tag'"

# 5. The tool is usable on a corpus it has never seen — including the scaffold,
#    which is the one part of the asset that writes rather than reads.
#
#    Every call runs from inside the scratch corpus. The tool discovers
#    `docs/decisions` from the working directory, and running it from this
#    repository would scaffold into this repository's own corpus, which is the
#    thing DR-0005 forbids and the thing this step exists to avoid.
corpus="$tmp/corpus"
mkdir -p "$corpus/docs/decisions"
git -C "$corpus" init -q
drs() { (cd "$corpus" && python3 "$skills/scripts/drs.py" "$@"); }
drs new "A record the adopter wrote" --author "adopter test" >/dev/null 2>&1 ||
    fail "the installed tool cannot scaffold a record"
record="$(find "$corpus/docs/decisions" -name '*.md' -print -quit)"
[ -n "$record" ] || fail "the scaffold wrote no record"
python3 - "$record" <<'PY' || fail "could not fill the scaffold"
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
text = text.replace('summary: ""', 'summary: "A record the adopter wrote, to prove the tool runs."')
text = text.replace("reviewers: []", 'reviewers: ["adopter test"]')
path.write_text(text, encoding="utf-8")
PY
drs index >/dev/null || fail "the installed tool cannot index a corpus"
drs check --strict >/dev/null || fail "the installed tool will not audit a corpus it scaffolded itself"

# 6. And the file is the tree at its tag, not merely a file that was uploaded.
#    This needs no trust in how the archive was produced.
python3 "$repo/scripts/release.py" verify-asset "$tag" "$tmp/$asset" >/dev/null ||
    fail "$asset is not the skill tree at $tag"

# 7. The provenance attestation. Every release that carries an asset carries one,
#    so its absence — or a verification that cannot run — is a failure, not a note.
gh attestation verify "$tmp/$asset" --repo "$slug" >/dev/null ||
    fail "no verifiable build provenance for $asset"

printf '%s\n' "$installed"
printf 'adopter test: ok\n'
