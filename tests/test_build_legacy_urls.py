"""Tests for tools/build-legacy-urls.py. All dump data here is made up."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "tools" / "build-legacy-urls.py"
spec = importlib.util.spec_from_file_location("build_legacy_urls", SCRIPT)
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)

BASE = "https://sc.heerenveen.org/forum/"


def normalise(path, mime="text/html"):
    return build.normalise("http://www.sc.heerenveen.org:80/forum/" + path, mime)


class NormaliseTest(unittest.TestCase):
    def assert_url(self, path, expected, kind, id_="", start=""):
        self.assertEqual(normalise(path), (BASE + expected, kind, id_, start))

    def assert_skipped(self, path, reason, mime="text/html"):
        self.assertEqual(normalise(path, mime), (None, reason, None, None))

    def test_strips_scheme_port_www_and_view_parameters(self):
        self.assert_url("viewtopic.php?t=42&sid=abc&sk=t&sd=a&st=0&highlight=x", "viewtopic.php?t=42", "topic", "42")

    def test_keeps_the_host_without_www(self):
        url = build.normalise("http://www.heerenveen.org/forum/faq.php", "text/html")[0]
        self.assertEqual(url, "https://heerenveen.org/forum/faq.php")

    def test_makes_numbers_canonical(self):
        self.assert_url("viewtopic.php?t=0042&start=030", "viewtopic.php?t=42&start=30", "topic", "42", "30")

    def test_drops_a_zero_start(self):
        self.assert_url("viewtopic.php?t=42&start=0", "viewtopic.php?t=42", "topic", "42")

    def test_reads_escaped_ampersands(self):
        self.assert_url("viewtopic.php?t=42&amp;start=30", "viewtopic.php?t=42&start=30", "topic", "42", "30")

    def test_post_wins_over_topic(self):
        self.assert_url("viewtopic.php?t=42&p=7", "viewtopic.php?p=7", "post", "7")

    def test_topic_without_a_number_is_invalid(self):
        self.assert_skipped("viewtopic.php?t=abc", "invalid")

    def test_boards(self):
        self.assert_url("viewforum.php?f=2&start=20", "viewforum.php?f=2&start=20", "forum", "2", "20")
        self.assert_skipped("viewforum.php", "invalid")
        self.assert_skipped("viewforum.php?f=2&mark=topics", "action")

    def test_both_profile_forms_become_one(self):
        expected = "memberlist.php?mode=viewprofile&u=5"
        self.assert_url("profile.php?mode=viewprofile&u=5", expected, "profile", "5")
        self.assert_url("memberlist.php?mode=viewprofile&u=5", expected, "profile", "5")
        self.assert_skipped("memberlist.php?mode=viewprofile", "invalid")

    def test_attachments_and_avatars(self):
        self.assert_url("download/file.php?id=09", "download/file.php?id=9", "attachment", "9")
        self.assert_url("file.php?avatar=1_2.jpg", "file.php?avatar=1_2.jpg", "avatar", "1_2.jpg")
        self.assert_skipped("download/file.php", "invalid")

    def test_feeds(self):
        self.assert_url("feed.php", "feed.php", "feed")
        self.assert_url("feed.php?f=2&t=42", "feed.php?f=2&t=42", "feed", "42")

    def test_index(self):
        self.assert_url("", "", "index")
        self.assert_url("index.php", "index.php", "index")
        self.assert_url("index.php?c=3", "index.php?c=3", "index", "3")

    def test_other_pages_keep_the_path_only(self):
        self.assert_url("posting.php?mode=reply&t=42", "posting.php", "other")

    def test_static_resources_are_skipped(self):
        for name in ("a.gif", "a.CSS", "a.js", "a.eot", "a.svg", "a.ttf", "a.otf", "a.woff", "a.woff2"):
            with self.subTest(name=name):
                self.assert_skipped("assets/" + name, "asset")
        self.assert_skipped("smiley", "asset", mime="image/gif")
        self.assert_skipped("webfont", "asset", mime="font/woff2")

    def test_outside_the_forum_is_skipped(self):
        result = build.normalise("http://sc.heerenveen.org/fansite.php?p=1", "text/html")
        self.assertEqual(result, (None, "outside-forum", None, None))


class ReadStatementTest(unittest.TestCase):
    def rows(self, text):
        return list(build.read_statement(text, "t"))

    def test_reads_numbers_strings_and_null(self):
        text = "INSERT INTO `t` VALUES\n(1,'a',NULL),\n(2,'',3);\n"
        self.assertEqual(self.rows(text), [["1", "a", "NULL"], ["2", "", "3"]])

    def test_reads_quotes_commas_and_brackets_inside_strings(self):
        text = "INSERT INTO `t` VALUES\n(1,'it''s, (x);'),\n(2,'a\\'b\\\\c');\n"
        self.assertEqual(self.rows(text), [["1", "it's, (x);"], ["2", "a'b\\c"]])

    def test_reads_every_statement_for_the_table(self):
        text = "INSERT INTO `t` VALUES\n(1);\nINSERT INTO `u` VALUES\n(9);\nINSERT INTO `t` VALUES\n(2);\n"
        self.assertEqual(self.rows(text), [["1"], ["2"]])


DUMP = """\
CREATE TABLE `topics` (
  `topic_id` int,
  `forum_id` int,
  `topic_moved_id` int
);
INSERT INTO `topics` VALUES
(100,2,0),
(101,4,100);
CREATE TABLE `forums` (
  `forum_id` int,
  `forum_type` int
);
INSERT INTO `forums` VALUES
(1,0),
(2,1),
(3,2),
(4,1);
INSERT INTO `posts` VALUES
(500,100,'text;
(999,'),
(501,100,'more');
/*!40000 ALTER TABLE `posts` ENABLE KEYS */;
"""


class ReadDumpTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "dump.sql"
            path.write_text(DUMP, encoding="utf8")
            cls.topics, cls.forums, cls.populated, cls.posts = build.read_dump(path)

    def test_topics_include_moved_shadows(self):
        self.assertEqual(self.topics, {"100", "101"})

    def test_every_forum_row_exists(self):
        self.assertEqual(self.forums, {"1", "2", "3", "4"})

    def test_only_boards_with_real_topics_are_populated(self):
        self.assertEqual(self.populated, {"2"})

    def test_reads_post_ids(self):
        self.assertEqual(self.posts, {"500", "501"})


if __name__ == "__main__":
    unittest.main()
