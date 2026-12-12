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

latest_with_asset() {
    gh release list --exclude-drafts --limit 100 --json tagName --jq '.[].tagName' 2>/dev/null |
        while read -r candidate; do
            if gh release view "$candidate" --json assets --jq '.assets[].name' 2>/dev/null |
                grep -qx "decisions-$candidate.tar.gz"; then
                printf '%s' "$candidate"
                break
            fi
        done
}

if [ "$#" -ge 1 ]; then
    tag="$1"
else
    tag="$(latest_with_asset)"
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

# 1. Fetch it the way https://github.com/plathrop/gwl-decisions/releases says to.
gh release download "$tag" --dir "$tmp" --pattern "$asset" --pattern SHA256SUMS ||
    fail "could not download $asset for $tag"

# 2. The checksum is what a person checks by hand, so it is what is checked here.
(cd "$tmp" && sha256sum --strict --check SHA256SUMS) >/dev/null ||
    fail "$asset does not match the published SHA256SUMS"

# 3. Install it where a harness looks: the artifact is the directory tree.
mkdir -p "$tmp/skills"
tar -xzf "$tmp/$asset" -C "$tmp/skills" || fail "$asset did not extract"
[ -f "$tmp/skills/decisions/SKILL.md" ] || fail "no decisions/SKILL.md in $asset"

# 4. Run it from the installed copy, with no checkout of this repository in play.
installed="$(python3 "$tmp/skills/decisions/scripts/drs.py" --version)"
printf '%s\n' "$installed" | head -1 | grep -qx "drs $tag" ||
    fail "the installed copy does not report $tag: $(printf '%s' "$installed" | head -1)"

# 5. The audit runs, against the only corpus available here. This is dogfood, not
#    compatibility evidence: the corpus moves with the tool (DR-0005).
python3 "$tmp/skills/decisions/scripts/drs.py" check --strict --dir "$repo/docs/decisions" >/dev/null ||
    fail "the installed tool will not audit a corpus"

# 6. And the file is the tree at its tag, not merely a file that was uploaded.
#    This needs no trust in how the archive was produced.
python3 scripts/release.py verify-asset "$tag" "$tmp/$asset" >/dev/null ||
    fail "$asset is not the skill tree at $tag"

# 7. The provenance attestation, when the forge has one.
if gh attestation verify "$tmp/$asset" --repo "$(gh repo view --json nameWithOwner --jq .nameWithOwner)" >/dev/null 2>&1; then
    printf '  ok: build provenance attested\n'
else
    printf 'adopter test: note — no verifiable build provenance for %s\n' "$asset"
fi

printf '%s\n' "$installed"
printf 'adopter test: ok\n'
