"""Tests for the forum's files in the repository: what Git tracks and what it ignores."""
import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SOURCE = [
    "composer.json",
    "composer.lock",
    "extend.php",
    "site.php",
    "flarum",
    "assets/css/custom.css",
    "public_html/index.php",
    "public_html/.htaccess",
    "public_html/favicon.ico",
    "public_html/favicon-16x16.png",
    "public_html/favicon-32x32.png",
    "public_html/apple-touch-icon.png",
    "public_html/android-chrome-192x192.png",
    "public_html/android-chrome-512x512.png",
    "public_html/site.webmanifest",
    "public_html/assets/styling/header2.webp",
    "public_html/assets/styling/fonts/dm-sans-v17-latin-regular.woff2",
    "public_html/smilies/icon_smile.gif",
]

STORAGE = ["cache", "formatter", "less", "locale", "logs", "sessions", "tmp", "views"]

PLACEHOLDERS = [f"storage/{folder}/.gitignore" for folder in STORAGE] + [
    "public_html/assets/avatars/.gitignore",
]

IGNORED = [
    "config.php",
    "auth.json",
    "vendor/autoload.php",
    "public_html/assets/forum.css",
    "public_html/assets/avatars/a1b2c3.png",
    "public_html/assets/logo-rbmhij1o.webp",
    "public_html/assets/files/2026-11-29/upload.png",
    "dump.sql",
    "dump.sql.gz",
] + [f"storage/{folder}/file" for folder in STORAGE + ["private-shared"]]


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def is_ignored(path):
    # --no-index: also ask about paths that are tracked, as a fresh clone would see them.
    return git("check-ignore", "-q", "--no-index", path).returncode == 0


class GitignoreTest(unittest.TestCase):
    def test_ignores_what_composer_flarum_and_the_server_write(self):
        for path in IGNORED:
            with self.subTest(path=path):
                self.assertTrue(is_ignored(path))

    def test_does_not_ignore_the_source(self):
        for path in SOURCE + PLACEHOLDERS:
            with self.subTest(path=path):
                self.assertFalse(is_ignored(path))


class TrackedFilesTest(unittest.TestCase):
    def setUp(self):
        self.tracked = set(git("ls-files").stdout.splitlines())

    def test_tracks_the_source(self):
        for path in SOURCE:
            with self.subTest(path=path):
                self.assertIn(path, self.tracked)

    def test_keeps_the_runtime_folders_with_placeholders(self):
        for path in PLACEHOLDERS:
            with self.subTest(path=path):
                self.assertIn(path, self.tracked)

    def test_the_console_script_is_executable(self):
        mode = git("ls-files", "-s", "flarum").stdout.split()[0]
        self.assertEqual(mode, "100755")


class ComposerStabilityTest(unittest.TestCase):
    PRE_RELEASE_ALLOWED = {"fof/gamification"}

    def setUp(self):
        self.manifest = json.loads((ROOT / "composer.json").read_text())
        self.lock = json.loads((ROOT / "composer.lock").read_text())

    def test_composer_chooses_stable_versions(self):
        self.assertEqual(self.manifest["minimum-stability"], "stable")
        self.assertEqual(self.lock["minimum-stability"], "stable")

    def test_only_the_listed_packages_may_be_a_pre_release(self):
        flagged = {
            name
            for name, constraint in self.manifest["require"].items()
            if "@" in constraint
        }
        self.assertEqual(flagged, self.PRE_RELEASE_ALLOWED)
        self.assertEqual(set(self.lock["stability-flags"]), self.PRE_RELEASE_ALLOWED)

    def test_the_lock_file_holds_no_other_pre_release(self):
        markers = ("alpha", "beta", "rc", "dev")
        pre_releases = {
            package["name"]
            for package in self.lock["packages"]
            if any(marker in package["version"].lower() for marker in markers)
        }
        self.assertLessEqual(pre_releases, self.PRE_RELEASE_ALLOWED)


if __name__ == "__main__":
    unittest.main()
