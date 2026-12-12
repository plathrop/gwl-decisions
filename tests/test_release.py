"""The release procedure's pure parts: shapes, headings, ordering.

The procedure itself is exercised end to end by `tests/release.sh`, which needs
a real origin and a signing key. These are the parts that are arithmetic on
strings, so they run in milliseconds and a failure says which one.
"""

import gzip
import io
import sys
import tarfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import release  # noqa: E402


class ReleaseDate(unittest.TestCase):
    def test_accepts_a_plain_date(self):
        self.assertTrue(release.is_release_date("2026-12-10"))

    def test_accepts_a_second_release_in_one_day(self):
        for suffix in "abcdefghijklmnopqrstuvwxyz":
            self.assertTrue(release.is_release_date(f"2026-12-10{suffix}"))

    def test_rejects_an_unreleased_version(self):
        # Before the first tag VERSION says so, and a release cannot be cut.
        self.assertFalse(release.is_release_date("unreleased"))

    def test_rejects_a_v_prefix(self):
        self.assertFalse(release.is_release_date("v2026-12-10"))

    def test_rejects_an_unpadded_date(self):
        self.assertFalse(release.is_release_date("2026-1-10"))

    def test_rejects_two_suffix_letters(self):
        self.assertFalse(release.is_release_date("2026-12-10ab"))

    def test_rejects_a_trailing_newline(self):
        self.assertFalse(release.is_release_date("2026-12-10\n"))

    def test_rejects_an_impossible_month(self):
        self.assertFalse(release.is_release_date("2026-13-45"))

    def test_rejects_an_impossible_day(self):
        for value in ("2026-02-30", "2026-04-31", "2026-00-00", "2026-01-32"):
            self.assertFalse(release.is_release_date(value), value)

    def test_rejects_the_twenty_ninth_of_february_in_a_common_year(self):
        self.assertFalse(release.is_release_date("2026-02-29"))

    def test_accepts_the_twenty_ninth_of_february_in_a_leap_year(self):
        self.assertTrue(release.is_release_date("2024-02-29"))

    def test_an_impossible_date_is_still_rejected_with_a_suffix(self):
        self.assertFalse(release.is_release_date("2026-02-30a"))


class Ordering(unittest.TestCase):
    def test_a_letter_sorts_after_the_date(self):
        self.assertTrue(release.is_older("2026-12-10", "2026-12-10a"))

    def test_letters_order_among_themselves(self):
        self.assertTrue(release.is_older("2026-12-10a", "2026-12-10b"))

    def test_a_later_date_is_not_older(self):
        self.assertFalse(release.is_older("2026-12-11", "2026-12-10"))

    def test_a_date_is_not_older_than_itself(self):
        self.assertFalse(release.is_older("2026-12-10", "2026-12-10"))


class ChangelogHeading(unittest.TestCase):
    def test_matches_the_heading_prepare_opens(self):
        self.assertTrue(release.has_changelog_section("## Unreleased\n\n## 2026-12-10\n", "2026-12-10"))

    def test_matches_a_bracketed_heading(self):
        self.assertTrue(release.has_changelog_section("## [2026-12-10]\n", "2026-12-10"))

    def test_matches_a_heading_with_a_trailing_space(self):
        self.assertTrue(release.has_changelog_section("## 2026-12-10 \n", "2026-12-10"))

    def test_does_not_match_a_longer_release(self):
        # `2026-12-10` must not be satisfied by a `2026-12-10a` section.
        self.assertFalse(release.has_changelog_section("## 2026-12-10a\n", "2026-12-10"))

    def test_does_not_match_a_subheading(self):
        self.assertFalse(release.has_changelog_section("### 2026-12-10\n", "2026-12-10"))

    def test_does_not_match_mid_line(self):
        self.assertFalse(release.has_changelog_section("text ## 2026-12-10\n", "2026-12-10"))

    def test_does_not_match_a_prefix(self):
        self.assertFalse(release.has_changelog_section("## 2026-12-100\n", "2026-12-10"))


class NamespacedTags(unittest.TestCase):
    def test_archive_tags_are_namespaced(self):
        # The release job triggers on flat tags only, and `verify` says so.
        self.assertTrue(release.is_namespaced("archive/records/initial"))

    def test_a_release_is_flat(self):
        self.assertFalse(release.is_namespaced("2026-12-10"))


class Identity(unittest.TestCase):
    def test_identity_is_the_hash_from_the_tool(self):
        # `drs.py --version` prints two lines; the second is the identity.
        self.assertRegex(release.identity(), r"^[0-9a-f]{12}$")


class Manifest(unittest.TestCase):
    """What "the asset is the tree at the tag" means: path, exec bit, bytes.

    Deliberately not the archive's bytes. Two archivers render one tree
    differently, and a check that compares headers fails on an adopter's machine
    for a reason that has nothing to do with the release. `tests/release.sh`
    checks the other half: that one archiver renders the same bytes twice.
    """

    @staticmethod
    def tar(entries):
        raw = io.BytesIO()
        with tarfile.open(fileobj=raw, mode="w") as archive:
            for name, mode, content in entries:
                info = tarfile.TarInfo(name)
                info.mode = mode
                info.size = len(content)
                archive.addfile(info, io.BytesIO(content))
        return raw.getvalue()

    def test_a_file_is_its_bytes(self):
        manifest = release.manifest_of_tar(self.tar([("decisions/SKILL.md", 0o644, b"x")]))
        self.assertIn("decisions/SKILL.md", manifest)
        executable, _ = manifest["decisions/SKILL.md"]
        self.assertFalse(executable)

    def test_the_executable_bit_is_part_of_it(self):
        executable, _ = release.manifest_of_tar(self.tar([("decisions/run.sh", 0o755, b"")]))[
            "decisions/run.sh"
        ]
        self.assertTrue(executable)

    def test_different_contents_differ(self):
        first = release.manifest_of_tar(self.tar([("decisions/VERSION", 0o644, b"2026-12-10")]))
        second = release.manifest_of_tar(self.tar([("decisions/VERSION", 0o644, b"2026-12-11")]))
        self.assertNotEqual(first, second)

    def test_directories_carry_nothing(self):
        self.assertEqual(release.manifest_of_tar(self.tar([])), {})

    def test_the_prefix_is_applied_to_every_entry(self):
        manifest = release.manifest_of_tar(self.tar([("SKILL.md", 0o644, b"")]), prefix="decisions/")
        self.assertEqual(list(manifest), ["decisions/SKILL.md"])

    def test_a_symlink_is_refused(self):
        # An installed skill is files and directories. A link in it points
        # somewhere the release does not describe, so it is not rendered.
        raw = io.BytesIO()
        with tarfile.open(fileobj=raw, mode="w") as archive:
            info = tarfile.TarInfo("decisions/link")
            info.type = tarfile.SYMTYPE
            info.linkname = "/etc/passwd"
            archive.addfile(info)
        with self.assertRaises(release.Refused):
            release.manifest_of_tar(raw.getvalue())

    def test_a_duplicate_path_is_refused(self):
        # Last-one-wins is how an archive hides a second copy behind the first:
        # what an installation extracts is then not what was compared.
        with self.assertRaises(release.Refused):
            release.manifest_of_tar(self.tar([("decisions/VERSION", 0o644, b"a"), ("decisions/VERSION", 0o644, b"b")]))

    def test_a_path_outside_the_archive_is_refused(self):
        for name in ("../outside", "decisions/../../outside", "/etc/passwd"):
            with self.assertRaises(release.Refused):
                release.manifest_of_tar(self.tar([(name, 0o644, b"")]))

    def test_a_directory_outside_the_archive_is_refused(self):
        # Directory members carry no content, so validating only the files would
        # leave the one entry that decides where everything after it lands. The
        # member is alone in the archive so the refusal can only come from it.
        raw = io.BytesIO()
        with tarfile.open(fileobj=raw, mode="w") as archive:
            info = tarfile.TarInfo("../outside/")
            info.type = tarfile.DIRTYPE
            archive.addfile(info)
        with self.assertRaises(release.Refused):
            release.manifest_of_tar(raw.getvalue())

    def test_something_that_is_not_a_tar_is_refused(self):
        with self.assertRaises(release.Refused):
            release.manifest_of_tar(b"this is not an archive")

    def test_a_truncated_archive_is_refused(self):
        raw = self.tar([("decisions/SKILL.md", 0o644, b"x" * 4096)])
        with self.assertRaises(release.Refused):
            release.manifest_of_tar(raw[:1024])

    def test_a_truncated_gzip_is_refused(self):
        # A truncated download is the case this has to survive. The decompressor
        # raises `EOFError` before tarfile sees a header, so catching only
        # `TarError` lets it out as a traceback. The content is chosen so the
        # archive does not compress to less than the slices below, which would
        # make this test pass by never truncating anything.
        content = bytes(range(256)) * 16
        compressed = gzip.compress(self.tar([("decisions/SKILL.md", 0o644, content)]), mtime=0)
        self.assertGreater(len(compressed), 212)
        for length in (20, 40, 212):
            with self.assertRaises(release.Refused):
                release.manifest_of_tar(compressed[:length])


class Slug(unittest.TestCase):
    def test_https_remote(self):
        self.assertEqual(release.slug_from_url("https://github.com/plathrop/gwl-decisions"), "plathrop/gwl-decisions")

    def test_https_remote_with_dot_git(self):
        self.assertEqual(
            release.slug_from_url("https://github.com/plathrop/gwl-decisions.git\n"), "plathrop/gwl-decisions"
        )

    def test_scp_like_remote(self):
        self.assertEqual(release.slug_from_url("git@github.com:plathrop/gwl-decisions.git"), "plathrop/gwl-decisions")

    def test_ssh_remote(self):
        self.assertEqual(
            release.slug_from_url("ssh://git@github.com/plathrop/gwl-decisions"), "plathrop/gwl-decisions"
        )

    def test_a_trailing_slash(self):
        self.assertEqual(release.slug_from_url("https://github.com/plathrop/gwl-decisions/"), "plathrop/gwl-decisions")


class ChangelogSection(unittest.TestCase):
    def test_one_release_does_not_swallow_the_next(self):
        text = "## 2026-12-10\n\nthe first\n\n## 2026-12-11\n\nthe second\n"
        self.assertEqual(release.changelog_section(text, "2026-12-10"), "the first\n")

    def test_the_last_section_runs_to_the_end(self):
        text = "## 2026-12-10\n\nonly this\n"
        self.assertEqual(release.changelog_section(text, "2026-12-10"), "only this\n")

    def test_a_missing_section_is_refused(self):
        with self.assertRaises(release.Refused):
            release.changelog_section("## 2026-12-10\n", "2026-12-11")


if __name__ == "__main__":
    unittest.main()
