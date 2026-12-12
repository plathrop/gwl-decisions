#!/usr/bin/env bash
#
# The release procedure, end to end, against a throwaway origin: the happy path
# and the refusals that matter. Needs git, python3, dprint and ssh-keygen.
#
# The clone signs with a key generated here and writes that key into its own
# .github/allowed_signers, so the test is hermetic and needs no credentials.
#
# Two things make the fixture independent of this repository's released state:
# the tags are stripped from the bare origin, and `VERSION` is reset to
# `unreleased` in the fixture's own commit. Without the first, the day a real
# release is tagged `prepare 2000-01-01` is refused as "older than the last
# release" and this script — which CI's format job runs — goes red on the
# release's own tag push. Without the second, a tag push starts from a VERSION
# that is already a release date and the first assertion passes for the wrong
# reason.
#
# Release dates are in 2000, so they can never collide with a real one.
#
# Usage: bash tests/release.sh
set -euo pipefail

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

origin="$tmp/origin.git"
work="$tmp/work"
first=2000-01-01
second=2000-01-02
unsigned=2000-01-03
backdated=1999-12-31
unpushed=2000-01-05

release() { python3 scripts/release.py "$@"; }

fail() {
    printf 'release test: FAIL: %s\n' "$1" >&2
    exit 1
}

ok() {
    printf 'ok: %s\n' "$1"
}

drop_tags_except() {
    local keep="${1:-}"
    git tag -l | while read -r tag; do
        [ "$tag" = "$keep" ] && continue
        git tag -d "$tag" >/dev/null
    done
}

expect_refusal() {
    local desc="$1"
    shift
    if "$@" >"$tmp/out" 2>&1; then
        cat "$tmp/out" >&2
        fail "expected a refusal: $desc"
    fi
    ok "refused: $desc"
}

# The commit under test, so the test exercises the branch rather than main.
head="$(git -C "$repo" rev-parse HEAD)"

ssh-keygen -q -t ed25519 -N "" -C release-test -f "$tmp/key"
git clone -q --bare "$repo" "$origin"
git -C "$origin" tag -l | while read -r tag; do
    git -C "$origin" tag -d "$tag" >/dev/null
done

git clone -q "$origin" "$work"
cd "$work"
# The bare clone's HEAD is whatever branch the working repository was on, and
# a release is cut from main, so name main at the commit under test.
git checkout -q -B main "$head"
git config user.name "Release Test"
git config user.email "release-test@example.invalid"
git config gpg.format ssh
git config user.signingkey "$tmp/key"
git config commit.gpgsign true

printf '%s %s\n' "$(git config user.email)" "$(cat "$tmp/key.pub")" \
    >.github/allowed_signers
printf 'unreleased\n' >decisions/VERSION
git add -A
git commit -q -m "test: a tag-free fixture, unreleased, with this clone's signing key"
# Forced on purpose: the fixture's main is the commit under test, and the origin
# inherits whatever main the working repository had. If main has moved ahead of
# the branch — a ledger commit landing while the branch is open, say — a plain
# push is rejected as non-fast-forward and the whole script stops before its
# first assertion. The bare origin is throwaway; nothing here needs its history.
git push -q --force origin main

[ -z "$(git tag -l)" ] || fail "the fixture inherited tags from this repository"
[ "$(cat decisions/VERSION)" = unreleased ] || fail "the fixture did not reset VERSION"
ok "the fixture starts tag-free and unreleased"

expect_refusal "an unreleased VERSION" release preflight
# Before anything is prepared, so the refusal has to come from the date itself.
# Run after `prepare`, `require_clean` would refuse and this would pass without
# any date validation at all.
expect_refusal "a date of the wrong shape" release prepare 2026-13
expect_refusal "an impossible calendar date" release prepare 2026-02-30

release prepare "$first" >/dev/null
[ "$(cat decisions/VERSION)" = "$first" ] || fail "prepare did not write VERSION"
grep -qx "## $first" CHANGELOG.md || fail "prepare did not open a CHANGELOG section"
ok "prepare bumped VERSION and opened the section"

expect_refusal "an uncommitted release" release preflight

git add -A
git commit -q -m "release: $first"
expect_refusal "a release commit that is not pushed" release preflight

git push -q origin main
release preflight >/dev/null
ok "preflight passes on a pushed, signed release commit"

release tag "an end-to-end test" >/dev/null
[ -n "$(git tag -l "$first")" ] || fail "tag did not create a local tag"
[ "$(git cat-file -t "$(git rev-parse "$first")")" = tag ] ||
    fail "the tag is not annotated"
ok "tag created an annotated tag"

git -c "gpg.ssh.allowedSignersFile=$PWD/.github/allowed_signers" verify-tag "$first" >/dev/null ||
    fail "the tag is not signed; the procedure signs release tags"
ok "the tag is signed"

# Output captured rather than piped into `grep -q`: the early exit closes the
# pipe and `pipefail` then reports the writer's SIGPIPE, not the match.
verify_out="$(release verify "$first" 2>&1)"
case "$verify_out" in
*"ok: $first is signed"*) ;;
*) fail "verify did not report the tag signature" ;;
esac
ok "verify reports the tag as signed"

release verify "$first" >/dev/null
ok "verify accepts the tag it just made"

expect_refusal "a second tag for the same release" release tag "again"
expect_refusal "a date older than the last release" release prepare 1999-12-31

release push >/dev/null
git ls-remote --tags "$origin" "refs/tags/$first" | grep -q . ||
    fail "push did not publish the tag"
ok "push published the tag"

release verify "$first" >/dev/null
ok "verify accepts the published tag"

# The asset is a rendering of the tag, so the same tag has to render to the same
# bytes twice, and what it renders has to be the tree. `git archive` is close and
# not enough, measured: archive a *tree* (`tag:path`) and git has no commit
# timestamp to use, so it stamps every entry with the current time; archive a
# *commit* with a pathspec and it is stable, but the modes it records follow
# `git config tar.umask`, so the same tag renders differently on two machines.
# Both are why build re-packs through tarfile instead of publishing archive
# output, and both are checked below.
release build "$first" >/dev/null
first_sum="$(sha256sum "dist/decisions-$first.tar.gz" | cut -d' ' -f1)"
sleep 1
release build "$first" >/dev/null
[ "$first_sum" = "$(sha256sum "dist/decisions-$first.tar.gz" | cut -d' ' -f1)" ] ||
    fail "build is not reproducible a second later"
ok "the asset renders identically a second later"

# A published checksum cannot depend on whose git config produced the file.
git config tar.umask 077
release build "$first" >/dev/null
[ "$first_sum" = "$(sha256sum "dist/decisions-$first.tar.gz" | cut -d' ' -f1)" ] ||
    fail "build depends on the renderer's git config tar.umask"
git config --unset tar.umask
ok "the asset does not depend on the renderer's tar.umask"

release verify-asset "$first" "dist/decisions-$first.tar.gz" >/dev/null
ok "verify-asset accepts the rendered asset"

# The artifact is the skill directory, not the repository.
if tar tzf "dist/decisions-$first.tar.gz" | grep -qv '^decisions/'; then
    fail "the asset carries something outside decisions/"
fi
[ -f dist/SHA256SUMS ] || fail "build did not write SHA256SUMS"
(cd dist && sha256sum --strict --check SHA256SUMS) >/dev/null ||
    fail "SHA256SUMS does not match the asset"
ok "the asset is decisions/ only, and SHA256SUMS checks against it"

# One changed byte in one file is exactly what the check exists to catch.
mkdir -p "$tmp/tamper"
tar xzf "dist/decisions-$first.tar.gz" -C "$tmp/tamper"
printf '\n' >>"$tmp/tamper/decisions/VERSION"
(cd "$tmp/tamper" && tar czf "$tmp/tampered.tar.gz" decisions)
expect_refusal "an asset whose contents are not the tag" release verify-asset "$first" "$tmp/tampered.tar.gz"

# A namespaced tag is an annotation, not a release, so it renders nothing.
git tag -a "archive/records/initial" -m "an annotation, not a release"
expect_refusal "an asset for a namespaced tag" release build "archive/records/initial"

# `actions/checkout` fetches a tag build a second time with `+<sha>:refs/tags/<tag>`,
# which force-points the local ref at the commit: the published tag is annotated,
# the local one is not. A plain fetch refuses to correct that and exits 1 with no
# message under --quiet, and cat-file then answers `commit` -- so verification
# has to force, and this is what the first release's CI run died on.
git tag -f "$first" "$(git rev-parse "$first^{commit}")" >/dev/null
[ "$(git cat-file -t "$first")" = commit ] || fail "could not simulate a lightweight local tag"
release verify "$first" >/dev/null
ok "verify repairs a tag that a checkout left pointing at the commit"

# Verification reads the tag, not the checkout: preparing the next release on
# main must not make the previous one unverifiable.
release prepare "$second" >/dev/null
git add -A
git commit -q -m "release: $second"
git push -q origin main
release verify "$first" >/dev/null
ok "verify still accepts an earlier release from a checkout that has moved on"

# A hand-made lightweight tag satisfies `push`'s old test — refs/tags/x^{commit}
# resolves for one — but not this one.
git tag "$second"
expect_refusal "verify on a lightweight tag" release verify "$second"
expect_refusal "push of a lightweight tag" release push
git tag -d "$second" >/dev/null

release tag "the second release" >/dev/null
release push >/dev/null
release verify "$second" >/dev/null
ok "a proper second release publishes and verifies"

# The check that carries the weight: a release commit that is not signed is
# refused whatever else is true — and a tag made by hand over it is caught
# afterwards, which is the job the release job in CI does.
release prepare "$unsigned" >/dev/null
git add -A
git -c commit.gpgsign=false commit -q -m "release: $unsigned (unsigned)"
git push -q origin main
expect_refusal "an unsigned release commit" release preflight

git tag -a "$unsigned" -m "an unsigned release, tagged by hand"
# A tag signature is reported, not required: DR-0004 makes the commit the signed
# thing. The procedure signs tags, so an unsigned one is worth saying out loud.
unsigned_out="$(release verify "$unsigned" 2>&1 || true)"
case "$unsigned_out" in
*"is unsigned; permitted"*) ;;
*) fail "verify did not report the unsigned tag" ;;
esac
ok "an unsigned tag is reported, not refused"
expect_refusal "verify on a release that skipped the procedure" release verify "$unsigned"
expect_refusal "push of a release that skipped the procedure" release push

# The date sequence is checked against history: a tag whose date goes backwards
# from the release before it is refused, even though its own date is valid and
# its commit is signed and on main.
printf '%s\n' "$backdated" >decisions/VERSION
python3 - "$backdated" <<'PY'
import pathlib
import sys

path = pathlib.Path("CHANGELOG.md")
text = path.read_text(encoding="utf-8")
path.write_text(text.replace("## Unreleased\n", f"## {sys.argv[1]}\n\n## Unreleased\n", 1), encoding="utf-8")
PY
git commit -q -am "a back-dated release, made by hand"
git push -q origin main
git tag -a "$backdated" -m "back-dated, on a commit newer than the last release"
expect_refusal "a back-dated release" release verify "$backdated"

# The ordering check is only as good as the tags it can see, so verification
# refreshes them: without that, a clone that has not fetched since the last
# release would publish a back-dated tag and CI would only catch it afterwards.
# The clone is made to look stale by dropping every tag but the one under test.
drop_tags_except "$backdated"
expect_refusal "a back-dated release from a clone with stale tags (verify)" release verify "$backdated"
drop_tags_except "$backdated"
expect_refusal "a back-dated release from a clone with stale tags (push)" release push

# A tag does not inherit the branch ruleset, so nothing but this stops a signed
# commit that main has never seen from being published.
release prepare "$unpushed" >/dev/null
git commit -q -am "release: $unpushed (signed, never pushed)"
git tag -a "$unpushed" -m "a tag on a commit main never saw"
expect_refusal "a signed tag whose commit never went through main" release push
expect_refusal "verify on a tag whose commit never went through main" release verify "$unpushed"

printf 'release test: ok\n'
