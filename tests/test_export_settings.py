"""Tests for tools/export-settings.py and tools/settings/export.php. All data here is made up.

The PHP part runs against a made-up SQLite database, with PHP from Docker
(tests/php.Dockerfile) or, without Docker, the local `php`. No server is used.
"""
import importlib.util
import json
import re
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools" / "export-settings.py"
spec = importlib.util.spec_from_file_location("export_settings", SCRIPT)
export_settings = importlib.util.module_from_spec(spec)
spec.loader.exec_module(export_settings)

IMAGE = "sc-heerenveen-forum-tests-php"
PREFIX = "fl_"

SECRET = "made-up-secret-3f9a"
SPAM_WORD = "made-up-spamword"
UNKNOWN_VALUE = "made-up-unknown-value"
MEMBER_EMAIL = "member@example.test"
HIDDEN_TAG = ("Made-up hidden tag", "made-up-hidden-slug", "Made-up hidden description")
RESTRICTED_TAG = ("Made-up restricted tag", "made-up-restricted-slug", "Made-up restricted description")
HIDDEN_GROUP = ("Made-up hidden group", "Made-up hidden groups")
CUSTOM_LESS = "@import url('/assets/styling/fonts.css');\r\n.Header { color: red; }\n"

SETTINGS = {
    "forum_title": "Made-up forum",
    "custom_less": CUSTOM_LESS,
    "custom_header": "<div class='Hero'>since 1998</div>",
    "custom_footer": "",
    "mail_from": "someone@example.test",  # withheld, differs from the default
    "mail_password": SECRET,  # withheld, no default
    "fof-anti-spam.confidence": "70",  # withheld, equals the default
    "fof-anti-spam.content-filter.blocked_words": SPAM_WORD,
    "made-up-extension.new_key": UNKNOWN_VALUE,
}


def find_php():
    """A command that runs PHP with the program on standard input, and how it sees a folder."""
    if shutil.which("docker"):
        build = subprocess.run(
            ["docker", "build", "-q", "-t", IMAGE, "-f", str(ROOT / "tests" / "php.Dockerfile"), str(ROOT / "tests")],
            capture_output=True,
        )
        if build.returncode == 0:
            return (
                lambda folder: ["docker", "run", "--rm", "-i", "--network", "none", "-v", f"{folder}:/forum:ro", IMAGE, "php", "--", "/forum"],
                lambda folder: "/forum",
            )
    if shutil.which("php"):
        return (lambda folder: ["php", "--", str(folder)], lambda folder: str(folder))
    return None


def make_database(path):
    db = sqlite3.connect(path)
    p = PREFIX
    db.executescript(f"""
        CREATE TABLE {p}settings (key VARCHAR(100) PRIMARY KEY, value TEXT);
        CREATE TABLE {p}groups (id INTEGER PRIMARY KEY, name_singular VARCHAR, name_plural VARCHAR, color VARCHAR,
            icon VARCHAR, is_hidden TINYINT(1) NOT NULL DEFAULT 0, created_at DATETIME, updated_at DATETIME, position INTEGER);
        CREATE TABLE {p}group_permission (group_id INTEGER, permission VARCHAR, created_at DATETIME);
        CREATE TABLE {p}group_user (user_id INTEGER, group_id INTEGER);
        CREATE TABLE {p}users (id INTEGER PRIMARY KEY, username VARCHAR, email VARCHAR);
        CREATE TABLE {p}tags (id INTEGER PRIMARY KEY, name VARCHAR, slug VARCHAR, description TEXT, color VARCHAR,
            position INTEGER, parent_id INTEGER, default_sort VARCHAR, is_restricted TINYINT(1) NOT NULL DEFAULT 0,
            is_hidden TINYINT(1) NOT NULL DEFAULT 0, discussion_count INTEGER NOT NULL DEFAULT 0, last_posted_at DATETIME,
            last_posted_discussion_id INTEGER, last_posted_user_id INTEGER, icon VARCHAR, created_at DATETIME,
            updated_at DATETIME, is_primary TINYINT(1) NOT NULL DEFAULT 0);
        CREATE TABLE {p}ranks (id INTEGER PRIMARY KEY, points INTEGER, name VARCHAR, color VARCHAR);
    """)
    db.executemany(f"INSERT INTO {p}settings VALUES (?, ?)", SETTINGS.items())
    db.executemany(f"INSERT INTO {p}groups (id, name_singular, name_plural, color, icon, is_hidden, position, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, '2026-11-29 10:11:12')", [
        (1, "Admin", "Admins", "#B72A2A", "fas fa-wrench", 0, 0),
        (2, "Guest", "Guests", None, None, 0, 1),
        (3, "Member", "Members", None, None, 0, 2),
        (5, *HIDDEN_GROUP, "#000000", None, 1, 3),
    ])
    db.executemany(f"INSERT INTO {p}group_permission VALUES (?, ?, '2026-11-29 10:11:12')", [
        (3, "discussion.reply"), (2, "viewForum"), (3, "startDiscussion"), (5, "tag2.viewForum"), (3, "tag3.startDiscussion"),
    ])
    db.execute(f"INSERT INTO {p}users VALUES (1, 'made-up-member', ?)", (MEMBER_EMAIL,))
    db.execute(f"INSERT INTO {p}group_user VALUES (1, 5)")
    db.executemany(f"INSERT INTO {p}tags (id, name, slug, description, color, position, is_restricted, is_hidden, discussion_count, last_posted_at, last_posted_user_id, is_primary) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 98765, '2026-11-29 10:11:12', 1, ?)", [
        (1, "Made-up public tag", "made-up-public", "Open to all", "#123456", 0, 0, 0, 1),
        (2, *HIDDEN_TAG, None, None, 0, 1, 0),
        (3, *RESTRICTED_TAG, "#654321", 1, 1, 0, 1),
    ])
    db.executemany(f"INSERT INTO {p}ranks VALUES (?, ?, ?, ?)", [(2, 100, "Made-up rank B", "#00ff00"), (1, 10, "Made-up rank A", "#ff0000")])
    db.commit()
    db.close()


def write_config(folder, database):
    (Path(folder) / "config.php").write_text(
        "<?php return ['debug' => false, 'database' => " + database + "];\n", encoding="utf-8"
    )


class ExportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.php = find_php()
        if cls.php is None:
            raise unittest.SkipTest("needs Docker or PHP")
        cls.program = export_settings.build_program(export_settings.read_allowlist(), export_settings.read_defaults())

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.forum = Path(tmp.name) / "forum"
        self.forum.mkdir()
        self.out = Path(tmp.name) / "out"
        make_database(self.forum / "forum.sqlite")
        write_config(self.forum, f"['driver' => 'sqlite', 'database' => '{self.php[1](self.forum)}/forum.sqlite', 'prefix' => '{PREFIX}']")

    def run_php(self):
        return subprocess.run(self.php[0](self.forum), input=self.program, capture_output=True, text=True)

    def export(self):
        result = self.run_php()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        export_settings.write_record(data, self.out)
        files = {f.name: f.read_bytes() for f in sorted(self.out.iterdir())}
        return result.stdout, files

    def test_withholds_values_outside_the_allowlist_and_keeps_their_names(self):
        stdout, files = self.export()
        everything = stdout + "".join(f.decode("utf-8") for f in files.values())
        for value in (SECRET, SPAM_WORD, UNKNOWN_VALUE, "someone@example.test"):
            self.assertNotIn(value, everything)
        settings = json.loads(files["settings.json"])
        self.assertEqual(set(settings), set(SETTINGS))
        self.assertEqual(settings["forum_title"]["value"], "Made-up forum")
        for key in ("mail_password", "mail_from", "fof-anti-spam.content-filter.blocked_words", "made-up-extension.new_key"):
            self.assertTrue(settings[key]["withheld"], key)
            self.assertNotIn("value", settings[key])

    def test_says_whether_a_withheld_value_differs_from_the_default(self):
        settings = json.loads(self.export()[1]["settings.json"])
        self.assertIs(settings["mail_from"]["differs"], True)
        self.assertIs(settings["fof-anti-spam.confidence"]["differs"], False)
        self.assertIsNone(settings["mail_password"]["differs"])
        self.assertIsNone(settings["made-up-extension.new_key"]["differs"])

    def test_hides_hidden_and_restricted_tags_and_hidden_groups(self):
        stdout, files = self.export()
        everything = stdout + "".join(f.decode("utf-8") for f in files.values())
        for text in HIDDEN_TAG + RESTRICTED_TAG + HIDDEN_GROUP:
            self.assertNotIn(text, everything)
        tags = json.loads(files["tags.json"])
        self.assertEqual([t["id"] for t in tags], [1, 2, 3])
        self.assertEqual(tags[0]["name"], "Made-up public tag")
        groups = json.loads(files["groups.json"])
        self.assertEqual(groups[0]["name_plural"], "Admins")
        self.assertEqual(groups[3], {"id": 5, "color": "#000000", "icon": None, "is_hidden": True, "position": 3})

    def test_shows_every_permission_per_group(self):
        permissions = json.loads(self.export()[1]["permissions.json"])
        self.assertEqual(permissions, {
            "2": ["viewForum"],
            "3": ["discussion.reply", "startDiscussion", "tag3.startDiscussion"],
            "5": ["tag2.viewForum"],
        })

    def test_exports_nothing_about_members_and_no_counters_or_timestamps(self):
        stdout, files = self.export()
        everything = stdout + "".join(f.decode("utf-8") for f in files.values())
        for text in (MEMBER_EMAIL, "made-up-member", "98765", "2026-11-29", "discussion_count", "last_posted", "created_at"):
            self.assertNotIn(text, everything)

    def test_writes_long_settings_to_files_of_their_own_byte_for_byte(self):
        files = self.export()[1]
        self.assertEqual(files["custom_less.less"], CUSTOM_LESS.encode("utf-8"))
        self.assertEqual(files["custom_header.html"], SETTINGS["custom_header"].encode("utf-8"))
        self.assertNotIn("custom_footer.html", files)  # empty, so no file
        settings = json.loads(files["settings.json"])
        self.assertEqual(settings["custom_less"]["value"], {"file": "custom_less.less"})

    def test_two_runs_give_identical_files(self):
        first = self.export()[1]
        second = self.export()[1]
        self.assertEqual(first, second)
        self.assertEqual([r["id"] for r in json.loads(first["ranks.json"])], [1, 2])

    def test_changes_nothing_in_the_database(self):
        before = (self.forum / "forum.sqlite").read_bytes()
        self.export()
        self.assertEqual((self.forum / "forum.sqlite").read_bytes(), before)

    def test_a_failed_connection_prints_no_connection_details(self):
        details = ("db.made-up-host.invalid", "made_up_database", "made_up_user", "made-up-password-77")
        write_config(self.forum, "['driver' => 'mysql', 'host' => '%s', 'port' => 3306, 'database' => '%s', "
                     "'username' => '%s', 'password' => '%s', 'prefix' => '']" % details)
        result = self.run_php()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("could not connect to the database", result.stderr)
        for text in details:
            self.assertNotIn(text, result.stdout + result.stderr)

    def drop_table(self, table):
        db = sqlite3.connect(self.forum / "forum.sqlite")
        db.execute(f"DROP TABLE {PREFIX}{table}")
        db.commit()
        db.close()

    def test_without_the_ranks_table_ranks_are_null(self):
        # fof/gamification creates the table only once it is switched on.
        self.drop_table("ranks")
        files = self.export()[1]
        self.assertEqual(json.loads(files["ranks.json"]), None)

    def test_a_failed_query_prints_no_database_details(self):
        self.drop_table("tags")
        result = self.run_php()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("could not read table tags", result.stderr)
        self.assertNotIn(PREFIX, result.stderr)
        self.assertNotIn("forum.sqlite", result.stderr)


class AllowlistTest(unittest.TestCase):
    # Kinds of settings that may never be published (issue #41). AccessToken is a search driver's name.
    FORBIDDEN = re.compile(r"pass|secret|(?<!Access)token|key|mail_(?!driver$|format$)|smtp|email|anti-spam|block|allowlist|pusher", re.I)

    def test_holds_no_secrets_personal_data_or_moderation_settings(self):
        for key in export_settings.read_allowlist():
            with self.subTest(key=key):
                self.assertIsNone(self.FORBIDDEN.search(key))

    def test_every_default_is_a_string(self):
        for key, value in export_settings.read_defaults().items():
            with self.subTest(key=key):
                self.assertIsInstance(value, str)
