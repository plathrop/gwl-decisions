#!/usr/bin/env python3
"""The release procedure, executable. `mise run release:*` wraps it.

    scripts/release.py prepare <YYYY-MM-DD[a-z]?>   bump VERSION, open a CHANGELOG section
    scripts/release.py preflight                    everything that must be true before a tag
    scripts/release.py tag "<headline>"             preflight, then create the annotated tag
    scripts/release.py push                         verify the tag, then publish it
    scripts/release.py verify <tag>                 everything a release tag must be
    scripts/release.py build <tag>                  render the release asset into dist/
    scripts/release.py verify-asset <tag> <path>    is this file the skill tree at the tag?

`preflight` is about a tag that does not exist yet. Everything about a tag that
does exist — annotated, its committed `VERSION` and `CHANGELOG.md`, its place in
the date sequence, its commit on `main` and signed — is `verify_release`, which
`push` runs before publishing and `verify` runs afterwards. CI runs `verify`, so
the detector is the same code as the procedure.

`build` and `verify-asset` are the same pair for the release's *asset*. The tag
is the authority and the asset is a rendering of it, so `build` renders and
`verify-asset` asks whether a given file is that tree. What it compares is the
content — paths, executable bits, bytes — and not the archive, because tar and
gzip versions disagree about headers and a check that only passes on the
archiver that produced the file would fail on an adopter's machine for a reason
that has nothing to do with the release.

Two things are deliberately not here: editing the CHANGELOG entry (that is
judgement) and pushing main (that is a merge, which has its own gate).

Python 3.11+, standard library only: the same floor the shipped tool promises,
because a release is cut on a machine that has that much and no more.
"""

from __future__ import annotations

import argparse
import datetime
import gzip
import hashlib
import io
import re
import subprocess
import sys
import tarfile
from pathlib import Path, PurePosixPath

REPO = Path(__file__).resolve().parent.parent
VERSION = REPO / "decisions" / "VERSION"
CHANGELOG = REPO / "CHANGELOG.md"
ALLOWED_SIGNERS = REPO / ".github" / "allowed_signers"
DRS = REPO / "decisions" / "scripts" / "drs.py"
DIST = REPO / "dist"

# A release is a date, with a trailing letter for a second release in one day.
# Fixed width, so release dates sort correctly as strings. This is the shape;
# `is_release_date` also requires the date to exist.
RELEASE_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}[a-z]?")

# The heading `prepare` opens, and an adopter may bracket: `## 2026-12-10` or
# `## [2026-12-10]`. The trailing boundary is what keeps `2026-12-10` from
# matching a `2026-12-10a` section.
CHANGELOG_HEADING = r"^## \[?{version}\]?(?:\s|$)"


class Refused(Exception):
    """The procedure will not continue, for a reason it can state."""


def try_run(*args: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(args, cwd=REPO, capture_output=True, text=True)
    except FileNotFoundError:
        raise Refused(f"{args[0]} is not on PATH; run through mise, or activate it first") from None


def run(*args: str) -> str:
    """Run a command in the repository and return its stripped stdout."""
    result = try_run(*args)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        # A command can exit non-zero with nothing to say -- `--quiet` swallows
        # some rejections entirely -- so the code is always reported.
        raise Refused(
            f"{' '.join(args)} failed (exit {result.returncode})"
            + (f": {detail}" if detail else ", with no output")
        )
    return result.stdout.strip()


def run_bytes(*args: str) -> bytes:
    """Binary stdout, for `git archive`. `try_run` is text mode and would mangle it."""
    try:
        result = subprocess.run(args, cwd=REPO, capture_output=True)
    except FileNotFoundError:
        raise Refused(f"{args[0]} is not on PATH; run through mise, or activate it first") from None
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).decode("utf-8", "replace").strip()
        raise Refused(
            f"{' '.join(args)} failed (exit {result.returncode})"
            + (f": {detail}" if detail else ", with no output")
        )
    return result.stdout


def ok(message: str) -> None:
    print(f"  ok: {message}")


def note(message: str) -> None:
    print(f"release: {message}")


# --- pure -----------------------------------------------------------------


def is_release_date(value: str) -> bool:
    """The shape and a real calendar date: `2026-13-45` is neither."""
    if RELEASE_DATE.fullmatch(value) is None:
        return False
    try:
        datetime.date.fromisoformat(value[:10])
    except ValueError:
        return False
    return True


def is_namespaced(tag: str) -> bool:
    """A tag with a slash names something other than a release, e.g. archive/x."""
    return "/" in tag


def has_changelog_section(text: str, version: str) -> bool:
    pattern = re.compile(CHANGELOG_HEADING.format(version=re.escape(version)), re.MULTILINE)
    return pattern.search(text) is not None


def is_older(candidate: str, than: str) -> bool:
    """Release dates order as strings: fixed width, then an optional letter."""
    return candidate < than


# --- what the repository says ---------------------------------------------


def version() -> str:
    """`VERSION` in the working tree: the release being prepared."""
    return VERSION.read_text(encoding="utf-8").strip()


def version_at(ref: str) -> str:
    """`VERSION` as committed at a ref, which is what a tag is verified against."""
    result = try_run("git", "show", f"{ref}:decisions/VERSION")
    if result.returncode != 0:
        raise Refused(f"{ref} has no decisions/VERSION; that is not a release")
    return result.stdout.strip()


def changelog_at(ref: str) -> str:
    result = try_run("git", "show", f"{ref}:CHANGELOG.md")
    if result.returncode != 0:
        raise Refused(f"{ref} has no CHANGELOG.md; that is not a release")
    return result.stdout


def release_tags() -> list[str]:
    return [tag for tag in run("git", "tag", "--list").splitlines() if is_release_date(tag)]


def newest_release_tag() -> str | None:
    tags = release_tags()
    return max(tags) if tags else None


def tag_commit(tag: str) -> str:
    """The commit a tag points at, annotated or not."""
    return run("git", "rev-parse", f"refs/tags/{tag}^{{commit}}")


def is_ancestor(ancestor: str, descendant: str) -> bool:
    return try_run("git", "merge-base", "--is-ancestor", ancestor, descendant).returncode == 0


def preceding_release(commit: str, exclude: str) -> str | None:
    """The latest release tag that came before `commit` in history.

    History, not dates: a tag can point anywhere and a date can lie, so the
    question "which release did this one follow?" is answered by ancestry.
    Tags on the very same commit are skipped, because history does not order two
    names for one commit — a second release in a day may not add a commit.
    """
    candidates = []
    for tag in release_tags():
        if tag == exclude:
            continue
        reached = tag_commit(tag)
        if reached != commit and is_ancestor(reached, commit):
            candidates.append(tag)
    return max(candidates) if candidates else None


def asset_name(tag: str) -> str:
    """The release asset's filename. The tag is in it so a download says what it is."""
    return f"decisions-{tag}.tar.gz"


def slug_from_url(url: str) -> str:
    """`owner/repo` from a git remote URL, in either shape."""
    url = re.sub(r"\.git$", "", url.strip().rstrip("/"))
    tail = url.split("://", 1)[1] if "://" in url else url.rsplit(":", 1)[-1]
    parts = [part for part in tail.split("/") if part]
    return "/".join(parts[-2:]) if len(parts) >= 2 else "owner/repo"


def repo_slug() -> str:
    """`owner/repo` from origin, for the verify instructions in the release notes."""
    return slug_from_url(run("git", "remote", "get-url", "origin"))


def skill_tree(ref: str) -> bytes:
    """`git archive` of the skill subtree at `ref`: uncompressed, unprefixed."""
    return run_bytes("git", "archive", "--format=tar", f"{ref}:decisions")


def require_contained(name: str) -> None:
    """A member's path stays inside the directory the archive is unpacked into.

    Checked on directories as well as files. An installation extracts over a
    skills directory, so a member called `../something` writes outside it, and
    skipping directory members without looking at their names would let one
    through unexamined.
    """
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts:
        raise Refused(
            f"{name} does not stay inside the archive; an installed skill is a directory and its contents"
        )


def archive_mode(member: tarfile.TarInfo) -> int:
    """The mode a rendered entry gets, independent of the archiver's umask.

    `git archive` records modes according to `git config tar.umask`, which is
    ambient: the same tag renders 0775/0664 on one machine and 0700/0600 on
    another. A published checksum cannot depend on which machine rendered it, so
    the mode is decided here instead of inherited.
    """
    if member.isdir() or member.mode & 0o111:
        return 0o755
    return 0o644


def manifest_of_tar(raw: bytes, prefix: str = "") -> dict[str, tuple[bool, str]]:
    """Content identity of a tar: path -> (executable bit, sha256 of the bytes).

    This, and not the compressed archive, is what "the asset is the tree at the
    tag" means. Archive headers are not worth comparing: they carry ownership,
    timestamps and format choices that differ between archivers and mean nothing
    to an adopter. What can change what runs is a path, a bit, and a byte.
    """
    manifest: dict[str, tuple[bool, str]] = {}
    seen: set[str] = set()
    try:
        with tarfile.open(fileobj=io.BytesIO(raw), mode="r") as archive:
            for member in archive.getmembers():
                require_contained(member.name)
                if member.name in seen:
                    # Last-one-wins is how an archive hides a second copy of a file
                    # behind the first: what gets extracted is not what was compared.
                    raise Refused(f"{member.name} appears twice in the archive; an installation has one of each path")
                seen.add(member.name)
                if member.isdir():
                    continue
                if not member.isfile():
                    raise Refused(
                        f"{member.name} is not a regular file; an installed skill is files and directories only"
                    )
                stream = archive.extractfile(member)
                if stream is None:
                    raise Refused(f"{member.name} has no contents in the archive")
                manifest[prefix + member.name] = (bool(member.mode & 0o111), hashlib.sha256(stream.read()).hexdigest())
    except (tarfile.TarError, EOFError, OSError) as exc:
        # `TarError` for something that is not an archive; `EOFError` for a gzip
        # stream that ends early, which is what a truncated download looks like —
        # the decompressor raises before tarfile ever sees a header. `OSError`
        # covers a truncated read. All three are the same answer: this is not a
        # file to be trusted with a comparison.
        raise Refused(f"not a readable archive: {exc}") from None
    return manifest


def tree_manifest(ref: str) -> dict[str, tuple[bool, str]]:
    """Every file under `decisions/` at `ref`, as the asset is expected to carry it."""
    return manifest_of_tar(skill_tree(ref), prefix="decisions/")


def changelog_section(text: str, version: str) -> str:
    """One release's section of the CHANGELOG, without its heading."""
    pattern = re.compile(CHANGELOG_HEADING.format(version=re.escape(version)), re.MULTILINE)
    match = pattern.search(text)
    if match is None:
        raise Refused(f"CHANGELOG.md has no section for {version}")
    rest = text[match.end() :]
    following = re.search(r"^## ", rest, re.MULTILINE)
    return (rest[: following.start()] if following else rest).strip() + "\n"


def identity() -> str:
    """The tool's identity, from the two-line `--version` interface."""
    for line in reversed(run(sys.executable or "python3", str(DRS), "--version").splitlines()):
        parts = line.split()
        if len(parts) == 2 and parts[0] == "identity":
            return parts[1]
    return "unknown"


# --- assertions -----------------------------------------------------------


def require_clean() -> None:
    if run("git", "status", "--porcelain"):
        raise Refused("working tree is dirty; commit before releasing, so the tag is a commit that exists")
    ok("working tree is clean")


def require_on_main() -> None:
    branch = run("git", "rev-parse", "--abbrev-ref", "HEAD")
    if branch != "main":
        raise Refused(f"on '{branch}'; releases are cut from main")
    ok("on main")


def require_tags_current() -> None:
    """Make the remote's tags authoritative before ordering or verifying.

    `--force` is not decoration. `actions/checkout` fetches a tag build twice and
    the second fetch force-points `refs/tags/<tag>` at the *commit*, so the local
    ref is lightweight while the published one is the annotated tag object. A
    plain `git fetch --tags` refuses to correct that ("would clobber existing
    tag") and exits 1 with nothing on stderr, and until it is corrected
    `git cat-file -t <tag>` answers `commit`, so verification fails as well.
    Forcing makes the remote authoritative, which is what verifying a published
    tag means.
    """
    result = try_run("git", "fetch", "--force", "--tags", "origin")
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise Refused(
            f"could not fetch tags from origin (exit {result.returncode})"
            + (f": {detail}" if detail else ", with no output")
        )


def require_pushed() -> None:
    """The tag will point at HEAD, so HEAD has to be what main already has.

    A tag does not inherit the branch ruleset and can point at any commit, so
    this is the assertion that a release came through main.
    """
    run("git", "fetch", "--quiet", "origin", "main")
    head = run("git", "rev-parse", "HEAD")
    origin = run("git", "rev-parse", "origin/main")
    if head != origin:
        raise Refused(
            "HEAD is not origin/main; push the release commit first, or the tag will point at something nobody has seen"
        )
    ok("HEAD is origin/main")


def require_signed(rev: str) -> None:
    result = try_run(
        "git",
        "-c",
        f"gpg.ssh.allowedSignersFile={ALLOWED_SIGNERS}",
        "verify-commit",
        rev,
    )
    if result.returncode != 0:
        raise Refused(f"{rev} is not signed by a key in .github/allowed_signers; this is the property the release rests on")
    ok(f"{rev} is signed by a key in .github/allowed_signers")


def require_release_date(value: str, label: str) -> str:
    if not is_release_date(value):
        raise Refused(
            f"{label} is '{value}'; expected YYYY-MM-DD, or YYYY-MM-DDx for a second release in one day"
        )
    return value


def require_changelog_section(text: str, value: str, label: str) -> None:
    if not has_changelog_section(text, value):
        raise Refused(
            f"{label} has no '## {value}' section; an adopter learns what changed there, and the audit cannot tell them"
        )
    ok(f"{label} has a section for {value}")


def require_tag_absent(value: str) -> None:
    if try_run("git", "rev-parse", "-q", "--verify", f"refs/tags/{value}").returncode == 0:
        raise Refused(f"tag {value} already exists; a release that is wrong is followed by another release, never re-cut")
    ok(f"tag {value} does not exist yet")


def require_not_older_than_the_last_release(value: str) -> None:
    require_tags_current()
    newest = newest_release_tag()
    if newest is None:
        ok("no earlier release to order against")
        return
    if is_older(value, newest):
        raise Refused(
            f"{value} is older than {newest}, the last release; the dates order the tags, so a backwards one breaks the sequence"
        )
    ok(f"{value} is not older than {newest}")


def require_on_main_history(commit: str, tag: str) -> None:
    run("git", "fetch", "--quiet", "origin", "main")
    if not is_ancestor(commit, "origin/main"):
        raise Refused(
            f"{tag} points at {commit}, which is not an ancestor of origin/main;"
            " a tag does not inherit the branch ruleset, so this is the property that has to be held"
        )
    ok(f"{tag} points at a commit on main")


def verify_release(tag: str) -> None:
    """Everything a release tag must be, read from the tag and not the checkout.

    One function, three callers: `push` runs it before publishing, `verify` runs
    it on a tag that may already be published, and CI runs `verify`. Reading
    from the tag is what lets an older release be checked from a checkout that
    has moved on, and what stops uncommitted metadata satisfying the check.

    The tags are refreshed first: the ordering check is only as good as the tags
    it can see, and a clone that has not fetched since the last release would
    otherwise be free to publish a back-dated one. `verify` already needs the
    remote for the ancestry check, so this adds no new dependency.
    """
    require_tags_current()
    if try_run("git", "rev-parse", "-q", "--verify", f"refs/tags/{tag}").returncode != 0:
        raise Refused(f"no tag {tag} in this repository; verify checks a tag that exists")
    if run("git", "cat-file", "-t", tag) != "tag":
        raise Refused(f"{tag} is not an annotated tag; a release is annotated, so the pin carries a message and a tagger")
    ok(f"{tag} is an annotated tag")

    signature = try_run("git", "-c", f"gpg.ssh.allowedSignersFile={ALLOWED_SIGNERS}", "verify-tag", tag)
    if signature.returncode == 0:
        ok(f"{tag} is signed")
    else:
        # Not a failure: DR-0004 makes the commit the signed thing and a tag
        # signature optional. This repository signs its tags anyway, so an
        # unsigned one is worth saying out loud.
        note(f"{tag} is unsigned; permitted, but this repository signs its release tags")

    committed = version_at(tag)
    if committed != tag:
        raise Refused(f"{tag} carries decisions/VERSION '{committed}'; a release's VERSION matches its tag")
    ok("VERSION matches the tag")

    require_changelog_section(changelog_at(tag), tag, f"{tag}:CHANGELOG.md")

    commit = tag_commit(tag)
    earlier = preceding_release(commit, exclude=tag)
    if earlier is not None:
        if not is_older(earlier, tag):
            raise Refused(
                f"{tag} is not later than {earlier}, the release before it; the dates order the tags, so a backwards one breaks the sequence"
            )
        ok(f"{tag} is later than {earlier}, the release before it")
    else:
        ok("no earlier release in history to order against")

    require_on_main_history(commit, tag)
    require_signed(commit)


# --- subcommands ----------------------------------------------------------


def cmd_prepare(date: str) -> int:
    require_release_date(date, "the release date")
    require_clean()
    require_on_main()
    require_tag_absent(date)
    require_not_older_than_the_last_release(date)

    # Nothing is written until everything that can refuse has refused, so a
    # refusal cannot leave a half-prepared release behind.
    text = CHANGELOG.read_text(encoding="utf-8")
    opens_section = not has_changelog_section(text, date)
    if opens_section and "## Unreleased\n" not in text:
        raise Refused("CHANGELOG.md has no '## Unreleased' heading to open a section above")

    VERSION.write_text(f"{date}\n", encoding="utf-8")
    if opens_section:
        CHANGELOG.write_text(text.replace("## Unreleased\n", f"## {date}\n\n## Unreleased\n", 1), encoding="utf-8")
        ok(f"opened a section for {date} in CHANGELOG.md")

    run("dprint", "fmt")

    note(f"{date} prepared")
    print(run(sys.executable or "python3", str(DRS), "--version"))
    print(
        f"""
Next, in order:

  1. write the CHANGELOG entry for {date}, ending with the identity above;
  2. commit and land it on main;
  3. mise run release:tag "<one-line headline>";
  4. mise run release:push.
"""
    )
    return 0


def cmd_preflight() -> int:
    require_clean()
    require_on_main()
    require_pushed()
    value = require_release_date(version(), "decisions/VERSION")
    require_not_older_than_the_last_release(value)
    require_changelog_section(CHANGELOG.read_text(encoding="utf-8"), value, "CHANGELOG.md")
    require_signed("HEAD")
    require_tag_absent(value)
    note(f"{value} is ready to tag ({identity()})")
    return 0


def cmd_tag(headline: str) -> int:
    if not headline.strip():
        raise Refused("the tag message is the release note's headline, so it cannot be empty")
    cmd_preflight()
    value = version()
    # Signed as a practice, not for the release's integrity: the commit signature
    # already attests the code and immutability freezes the pin. A tag signature
    # is what makes a forge show the tag as verified, and an "Unverified" badge on
    # a release is a signal nobody should have to explain away.
    run("git", "tag", "-s", "-m", headline, value)
    note(f"tagged {value}")
    print("  next: mise run release:push")
    return 0


def cmd_push() -> int:
    require_on_main()
    # The release being published is the one HEAD carries, not whatever the
    # working tree has been edited to say since.
    value = require_release_date(version_at("HEAD"), "decisions/VERSION at HEAD")
    if try_run("git", "rev-parse", "-q", "--verify", f"refs/tags/{value}").returncode != 0:
        raise Refused(f'no local tag {value}; run: mise run release:tag "<headline>"')

    verify_release(value)

    local = run("git", "rev-parse", f"refs/tags/{value}")
    run("git", "push", "--quiet", "origin", f"refs/tags/{value}")
    remote = run("git", "ls-remote", "--tags", "origin", f"refs/tags/{value}").split("\t")
    remote_oid = remote[0] if remote else ""
    if remote_oid != local:
        raise Refused(
            f"origin has {remote_oid or 'nothing'} at {value}, not {local}; check the remote before trusting this release"
        )
    note(f"{value} is published")
    print(f"  identity: {identity()}")
    return 0


def build_asset(tag: str) -> Path:
    """Render `tag` into `dist/`.

    The tag is the authority; this is a rendering of it, so the rendering has to
    be reproducible or the checksum it is published with means nothing.

    `git archive` gets close and is not enough, for two measured reasons
    (`EVIDENCE.md`). Archive a *tree* — `git archive <tag>:decisions` — and it is
    not stable even on one machine: a tree carries no commit timestamp, so git
    stamps every entry with the current time and `SOURCE_DATE_EPOCH` does not
    change that. Archive a *commit* with a pathspec and it is stable across runs,
    but the modes it records come from `git config tar.umask`, which is ambient —
    the same tag renders 0775/0664 on one machine and 0700/0600 on another.

    Re-packing through `tarfile` is what makes those ours to fix, so the bytes do
    not depend on whose git config rendered them.
    """
    epoch = int(run("git", "log", "-1", "--format=%ct", f"refs/tags/{tag}^{{commit}}"))

    tar = io.BytesIO()
    with tarfile.open(fileobj=io.BytesIO(skill_tree(tag)), mode="r") as source:
        with tarfile.open(fileobj=tar, mode="w", format=tarfile.PAX_FORMAT) as rendered:
            root = tarfile.TarInfo("decisions")
            root.type = tarfile.DIRTYPE
            root.mode = 0o755
            root.mtime = epoch
            rendered.addfile(root)

            for member in sorted(source.getmembers(), key=lambda entry: entry.name):
                info = tarfile.TarInfo(f"decisions/{member.name}")
                info.mode = archive_mode(member)
                info.mtime = epoch
                if member.isdir():
                    info.type = tarfile.DIRTYPE
                    rendered.addfile(info)
                    continue
                if not member.isfile():
                    raise Refused(
                        f"{member.name} is not a regular file; an installed skill is files and directories only"
                    )
                stream = source.extractfile(member)
                if stream is None:
                    raise Refused(f"{member.name} has no contents at {tag}")
                info.size = member.size
                rendered.addfile(info, stream)

    DIST.mkdir(exist_ok=True)
    path = DIST / asset_name(tag)
    path.write_bytes(gzip.compress(tar.getvalue(), compresslevel=9, mtime=0))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    (DIST / "SHA256SUMS").write_text(f"{digest}  {path.name}\n", encoding="utf-8")
    (DIST / "RELEASE-NOTES.md").write_text(release_notes(tag, path.name, digest), encoding="utf-8")
    ok(f"rendered {path.name} ({digest})")
    return path


def release_notes(tag: str, name: str, digest: str) -> str:
    """The release body: what changed, what the file is, and how to check it.

    Everything comes from the tag, not the checkout: `build` is run against
    historical tags as well as the newest, and a release note that described the
    working tree would describe the wrong release.
    """
    slug = repo_slug()
    return f"""
## What changed

{changelog_section(changelog_at(tag), tag)}
## The asset

`{name}` is the skill directory as it stands at tag `{tag}` — the tree, and
nothing about this repository that is not the skill. The tag is the authority;
this file is a rendering of it.

```
{digest}  {name}
```

## Checking it

```bash
sha256sum -c SHA256SUMS
gh attestation verify {name} --repo {slug}
git clone --branch {tag} https://github.com/{slug} /tmp/gwl-decisions
python3 /tmp/gwl-decisions/scripts/release.py verify-asset {tag} {name}
```

The last one rebuilds the tree from the tag and compares it with this file —
path, executable bit and content, not the archive's bytes — so it holds whatever
archiver produced the file. It runs from a clone of the upstream repository and
reports how many files it compared.

The installed copy answers the other question, of which release and which rules
it carries:

```
python3 decisions/scripts/drs.py --version
```

## Installing it

Extract it wherever your harness looks for skills. The upstream repository's
`decisions/README.md` describes both supported modes: vendored (commit the
extraction) and fetched (download at check time). What is supported is a
release. A fork is yours to keep and yours to maintain.
"""


def cmd_build(tag: str) -> int:
    if is_namespaced(tag):
        raise Refused(f"{tag} is not a release tag; there is no asset for it")
    require_release_date(tag, "the tag to render")
    verify_release(tag)
    path = build_asset(tag)
    if manifest_of_tar(path.read_bytes()) != tree_manifest(tag):
        raise Refused("the file just rendered is not the tree at the tag; that is a defect in build, not in the release")
    ok("the asset is the tree at the tag")
    print(f"  next: commit and push tag {tag}; the Release workflow renders and publishes it")
    return 0


def cmd_verify_asset(tag: str, path: str) -> int:
    if is_namespaced(tag):
        raise Refused(f"{tag} is not a release tag; it has no asset")
    require_release_date(tag, "the tag the asset belongs to")
    asset = Path(path)
    if not asset.is_file():
        raise Refused(f"no file at {asset}")
    verify_release(tag)

    expected = tree_manifest(tag)
    actual = manifest_of_tar(asset.read_bytes())
    if actual == expected:
        ok(f"{asset.name} is the skill tree at {tag} ({len(expected)} files)")
        return 0

    missing = sorted(set(expected) - set(actual))
    extra = sorted(set(actual) - set(expected))
    changed = sorted(name for name in set(expected) & set(actual) if expected[name] != actual[name])
    detail = []
    if missing:
        detail.append(f"missing: {', '.join(missing[:5])}{' …' if len(missing) > 5 else ''}")
    if extra:
        detail.append(f"not at {tag}: {', '.join(extra[:5])}{' …' if len(extra) > 5 else ''}")
    if changed:
        detail.append(f"differs: {', '.join(changed[:5])}{' …' if len(changed) > 5 else ''}")
    raise Refused(f"{asset.name} is not the skill tree at {tag}; " + "; ".join(detail))


def cmd_verify(tag: str) -> int:
    if is_namespaced(tag):
        note(f"{tag} is not a release tag; nothing to verify")
        return 0
    if not is_release_date(tag):
        raise Refused(
            f"'{tag}' is a flat tag that is not a release date; releases are YYYY-MM-DD,"
            " and any other tag belongs under a prefix such as archive/"
        )
    verify_release(tag)
    note(f"{tag} verified ({identity()})")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="release.py",
        description="The release procedure. `mise run release:*` wraps it.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    commands = parser.add_subparsers(dest="command", required=True)

    prepare = commands.add_parser("prepare", help="bump VERSION and open a CHANGELOG section")
    prepare.add_argument("date", help="the release date: YYYY-MM-DD, or YYYY-MM-DDx for a second in one day")
    prepare.set_defaults(func=lambda args: cmd_prepare(args.date))

    preflight = commands.add_parser("preflight", help="everything that must be true before a tag exists")
    preflight.set_defaults(func=lambda args: cmd_preflight())

    tag = commands.add_parser("tag", help="preflight, then create the annotated tag")
    tag.add_argument("headline", help="the release note's headline, which becomes the tag message")
    tag.set_defaults(func=lambda args: cmd_tag(args.headline))

    push = commands.add_parser("push", help="verify the tag, then publish it")
    push.set_defaults(func=lambda args: cmd_push())

    verify = commands.add_parser("verify", help="everything a release tag must be")
    verify.add_argument("tag", help="the tag to verify, e.g. 2026-12-10")
    verify.set_defaults(func=lambda args: cmd_verify(args.tag))

    build = commands.add_parser("build", help="render the release asset for a tag into dist/")
    build.add_argument("tag", help="the tag to render, e.g. 2026-12-10")
    build.set_defaults(func=lambda args: cmd_build(args.tag))

    verify_asset = commands.add_parser("verify-asset", help="is this file the skill tree at the tag?")
    verify_asset.add_argument("tag", help="the tag the asset belongs to")
    verify_asset.add_argument("path", help="the asset file to check")
    verify_asset.set_defaults(func=lambda args: cmd_verify_asset(args.tag, args.path))

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Refused as exc:
        print(f"release: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
