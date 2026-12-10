#!/usr/bin/env bash
#
# The release procedure, end to end, against a throwaway origin: the happy path
# and the refusals that matter. Needs git, python3, dprint and ssh-keygen.
#
# The clone signs with a key generated here and writes that key into its own
# .github/allowed_signers, so the test is hermetic and needs no credentials.
#
# Usage: bash tests/release.sh
set -euo pipefail

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

origin="$tmp/origin.git"
work="$tmp/work"

fail() {
    printf 'release test: FAIL: %s\n' "$1" >&2
    exit 1
}

ok() {
    printf 'ok: %s\n' "$1"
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
git add .github/allowed_signers
git commit -q -m "test: this clone's own signing key"
git push -q origin main

expect_refusal "an unreleased VERSION" bash scripts/release check

bash scripts/release prepare 2026-12-11 >/dev/null
[ "$(cat decisions/VERSION)" = "2026-12-11" ] || fail "prepare did not write VERSION"
grep -q '^## 2026-12-11$' CHANGELOG.md || fail "prepare did not open a CHANGELOG section"
ok "prepare bumped VERSION and opened the section"

expect_refusal "an uncommitted release" bash scripts/release check

git add -A
git commit -q -m "release: 2026-12-11"
expect_refusal "a release commit that is not pushed" bash scripts/release check

git push -q origin main
bash scripts/release check >/dev/null
ok "check passes on a pushed, signed release commit"

bash scripts/release tag "an end-to-end test" >/dev/null
[ -n "$(git tag -l 2026-12-11)" ] || fail "tag did not create a local tag"
[ "$(git cat-file -t "$(git rev-parse 2026-12-11)")" = tag ] ||
    fail "the tag is not annotated"
ok "tag created an annotated tag"

expect_refusal "a second tag for the same release" bash scripts/release tag "again"

bash scripts/release push >/dev/null
git ls-remote --tags "$origin" "refs/tags/2026-12-11" | grep -q . ||
    fail "push did not publish the tag"
ok "push published the tag"

# The check that carries the weight: a release commit that is not signed must be
# refused, whatever else is true.
bash scripts/release prepare 2026-12-12 >/dev/null
git add -A
git -c commit.gpgsign=false commit -q -m "release: 2026-12-12 (unsigned)"
git push -q origin main
expect_refusal "an unsigned release commit" bash scripts/release check

printf 'release test: ok\n'
