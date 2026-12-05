#!/usr/bin/env python3
"""Tests for reanchor_cites.py. Run: python3 -m unittest scripts/test_reanchor.py

Every test builds its own old/new code folders and course files in a temp dir.
Standard library only.
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reanchor_cites as rc  # noqa: E402


def lines(*items):
    return "\n".join(items) + "\n"


class Fixture:
    """A temp dir with old/ and new/ code roots and a course file helper."""

    def __init__(self, test):
        self._tmp = tempfile.TemporaryDirectory()
        test.addCleanup(self._tmp.cleanup)
        self.dir = self._tmp.name
        self.old = os.path.join(self.dir, "old")
        self.new = os.path.join(self.dir, "new")
        os.makedirs(self.old)
        os.makedirs(self.new)

    def code(self, rel, old_text, new_text=None):
        for root, text in ((self.old, old_text), (self.new, new_text)):
            if text is None:
                continue
            p = os.path.join(root, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as fh:
                fh.write(text)

    def course(self, name, text):
        p = os.path.join(self.dir, name)
        with open(p, "w") as fh:
            fh.write(text)
        return p

    def read(self, path):
        with open(path) as fh:
            return fh.read()

    def run(self, files, *extra):
        argv = list(files) + ["--pair", f"{self.old}={self.new}"] + list(extra)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = rc.main(argv)
        return code, out.getvalue()

    def classes(self, path, *extra):
        report = os.path.join(self.dir, "report.json")
        code, out = self.run([path], "--report", report, *extra)
        with open(report) as fh:
            data = json.load(fh)
        return code, [(c["text"], c["class"], c.get("new")) for c in data["cites"]], out


OLD = lines("a", "b", "c", "d", "e", "f")  # 6 lines
SHIFTED = lines("x", "y", "a", "b", "c", "d", "e", "f")  # 2 lines inserted on top


class ClassTests(unittest.TestCase):
    def test_same(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, OLD)
        md = fx.course("c.md", "see `src/m.py:3`\n")
        code, cites, _ = fx.classes(md)
        self.assertEqual(cites, [("src/m.py:3", "SAME", None)])
        self.assertEqual(code, 0)

    def test_moved(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, SHIFTED)
        md = fx.course("c.md", "see `src/m.py:3`\n")
        code, cites, _ = fx.classes(md)
        self.assertEqual(cites, [("src/m.py:3", "MOVED", "5")])
        self.assertEqual(code, 0)

    def test_changed_line(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, lines("a", "b", "C!", "d", "e", "f"))
        md = fx.course("c.md", "see `src/m.py:3` and `src/m.py:4`\n")
        code, cites, out = fx.classes(md)
        self.assertEqual(cites[0][1], "CHANGED")
        self.assertEqual(cites[1][1], "SAME")
        self.assertEqual(code, 2)
        self.assertIn("CHANGED (1)", out)

    def test_range_straddling_change_is_changed(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, lines("a", "b", "c", "D!", "e", "f"))
        md = fx.course("c.md", "see `src/m.py:2-5`\n")
        _, cites, _ = fx.classes(md)
        self.assertEqual(cites, [("src/m.py:2-5", "CHANGED", None)])

    def test_range_moves_as_a_block(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, SHIFTED)
        md = fx.course("c.md", "see `src/m.py:2-4`\n")
        _, cites, _ = fx.classes(md)
        self.assertEqual(cites, [("src/m.py:2-4", "MOVED", "4-6")])

    def test_gone(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, None)
        md = fx.course("c.md", "see `src/m.py:3`\n")
        code, cites, out = fx.classes(md)
        self.assertEqual(cites, [("src/m.py:3", "GONE", None)])
        self.assertEqual(code, 2)
        self.assertIn("GONE (1)", out)

    def test_outside_unknown_path_and_outside_dir(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, SHIFTED)
        fx.code("log/build.md", OLD, SHIFTED)
        md = fx.course("c.md", "`nowhere/q.py:3` `log/build.md:3` `src/m.py:3`\n")
        code, cites, _ = fx.classes(md, "--outside", os.path.join(fx.old, "log"))
        self.assertEqual([c[1] for c in cites], ["OUTSIDE", "OUTSIDE", "MOVED"])
        self.assertEqual(code, 0)

    def test_outside_is_not_rewritten(self):
        fx = Fixture(self)
        fx.code("log/build.md", OLD, SHIFTED)
        md = fx.course("c.md", "`log/build.md:3`\n")
        fx.run([md], "--outside", os.path.join(fx.old, "log"), "--write")
        self.assertEqual(fx.read(md), "`log/build.md:3`\n")

    def test_bind_shorthand(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, SHIFTED)
        md = fx.course("c.md", "first `src/m.py:3`, then :4 and `:5`\n")
        code, cites, out = fx.classes(md)
        self.assertEqual([c[1] for c in cites], ["MOVED", "BIND", "BIND"])
        self.assertEqual(code, 2)
        self.assertIn("BIND (2)", out)
        self.assertIn("guess file: src/m.py", out)

    def test_time_and_prose_colons_are_not_bind(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, OLD)
        md = fx.course("c.md", "At 10:30 note: 5 things. Ratio a:3.\n")
        code, cites, _ = fx.classes(md)
        self.assertEqual(cites, [])
        self.assertEqual(code, 0)

    def test_repeated_identical_lines_not_falsely_moved(self):
        fx = Fixture(self)
        old = lines("def f():", "    x = (", "        1", "    )", "", "    return None",
                    "", "def g():", "    y = (", "        2", "    )", "", "    return None")
        new = old.replace("def g():", "def g(z):")  # one edit; shifts nothing
        fx.code("src/m.py", old, new)
        md = fx.course("c.md", "`src/m.py:4` `src/m.py:5` `src/m.py:8` `src/m.py:11` `src/m.py:13`\n")
        _, cites, _ = fx.classes(md)
        self.assertEqual([c[1] for c in cites],
                         ["SAME", "SAME", "CHANGED", "SAME", "SAME"])

    def test_repeated_lines_after_insert_map_by_position(self):
        fx = Fixture(self)
        old = lines("def f():", "    return None", "", "def g():", "    return None")
        new = lines("# top", "def f():", "    return None", "", "def g():", "    return None")
        fx.code("src/m.py", old, new)
        md = fx.course("c.md", "`src/m.py:2` `src/m.py:5`\n")
        _, cites, _ = fx.classes(md)
        self.assertEqual([(c[1], c[2]) for c in cites], [("MOVED", "3"), ("MOVED", "6")])


class WriteTests(unittest.TestCase):
    def test_ten_vs_hundred(self):
        fx = Fixture(self)
        old = lines(*[f"line{i}" for i in range(1, 121)])
        new = "extra\n" + old
        fx.code("src/m.py", old, new)
        md = fx.course("c.md", "`src/m.py:10` and `src/m.py:100`\n")
        fx.run([md], "--write")
        self.assertEqual(fx.read(md), "`src/m.py:11` and `src/m.py:101`\n")

    def test_chained_mapping_in_one_pass(self):
        fx = Fixture(self)
        # old 10 -> 12 (two lines inserted before), old 12 -> 15 (one more before it)
        old = lines(*[f"l{i}" for i in range(1, 21)])
        rows = [f"l{i}" for i in range(1, 21)]
        rows[9:9] = ["n1", "n2"]      # before old line 10
        rows[13:13] = ["n3"]          # between old 11 and old 12 (index shifted by 2)
        new = lines(*rows)
        fx.code("src/m.py", old, new)
        self.assertEqual(rows.index("l10") + 1, 12)
        self.assertEqual(rows.index("l12") + 1, 15)
        md = fx.course("c.md", "`src/m.py:10` `src/m.py:12`\n")
        fx.run([md], "--write")
        self.assertEqual(fx.read(md), "`src/m.py:12` `src/m.py:15`\n")

    def test_bare_path_stays_bare(self):
        fx = Fixture(self)
        fx.code("src/pkg/m.py", OLD, SHIFTED)
        md = fx.course("c.md", "see `m.py:3`\n")
        _, cites, _ = fx.classes(md)
        self.assertEqual(cites, [("m.py:3", "MOVED", "5")])
        fx.run([md], "--write")
        self.assertEqual(fx.read(md), "see `m.py:5`\n")

    def test_html_attribute_cite_rewritten(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, SHIFTED)
        page = fx.course("p.html",
                         '<code class="src" data-cite="src/m.py:3">src/m.py:3</code>\n')
        fx.run([page], "--write")
        self.assertEqual(
            fx.read(page),
            '<code class="src" data-cite="src/m.py:5">src/m.py:5</code>\n')

    def test_write_leaves_changed_untouched(self):
        fx = Fixture(self)
        new = lines("x", "a", "b", "C!", "d", "e", "f")
        fx.code("src/m.py", OLD, new)
        md = fx.course("c.md", "`src/m.py:2` `src/m.py:3` `src/m.py:2-4` `:2` `gone/q.py:1`\n")
        code, _ = fx.run([md], "--write")
        self.assertEqual(
            fx.read(md), "`src/m.py:3` `src/m.py:3` `src/m.py:2-4` `:2` `gone/q.py:1`\n")
        self.assertEqual(code, 2)

    def test_dry_run_writes_nothing(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, SHIFTED)
        text = "`src/m.py:3`\n"
        md = fx.course("c.md", text)
        fx.run([md])
        self.assertEqual(fx.read(md), text)

    def test_range_rewritten_both_ends(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, SHIFTED)
        md = fx.course("c.md", "`src/m.py:2-4`\n")
        fx.run([md], "--write")
        self.assertEqual(fx.read(md), "`src/m.py:4-6`\n")


class ExitCodeTests(unittest.TestCase):
    def test_exit_zero_when_clean(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, SHIFTED)
        md = fx.course("c.md", "`src/m.py:3` `src/m.py:1`\n")
        code, _ = fx.run([md])
        self.assertEqual(code, 0)

    def test_exit_two_when_changed(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, lines("a", "b", "c!", "d", "e", "f"))
        md = fx.course("c.md", "`src/m.py:3`\n")
        code, _ = fx.run([md])
        self.assertEqual(code, 2)

    def test_exit_one_on_usage_error(self):
        fx = Fixture(self)
        md = fx.course("c.md", "x\n")
        self.assertEqual(rc.main([md, "--pair", "nonsense"]), 1)
        self.assertEqual(rc.main([md]), 1)
        self.assertEqual(rc.main([os.path.join(fx.dir, "missing.md"),
                                  "--pair", f"{fx.old}={fx.new}"]), 1)


class FixTests(unittest.TestCase):
    """Regressions from the adversarial review."""

    def test_reversed_range_is_changed_not_a_crash(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, SHIFTED)
        md = fx.course("c.md", "`src/m.py:4-2`\n")
        code, cites, _ = fx.classes(md)
        self.assertEqual([c[1] for c in cites], ["CHANGED"])
        self.assertEqual(code, 2)

    def test_non_utf8_bytes_survive_write(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, SHIFTED)
        md = fx.course("c.md", "x\n")
        with open(md, "wb") as fh:
            fh.write(b"caf\xe9 src/m.py:3\n")
        fx.run([md], "--write")
        with open(md, "rb") as fh:
            self.assertEqual(fh.read(), b"caf\xe9 src/m.py:5\n")

    def test_cite_after_dash_or_slash(self):
        fx = Fixture(self)
        fx.code("m.py", OLD, SHIFTED)
        md = fx.course("c.md", "m.py:2-m.py:3 m.py:1/m.py:2\n")
        code, cites, _ = fx.classes(md)
        self.assertEqual([c[1] for c in cites], ["MOVED"] * 4)
        fx.run([md], "--write")
        self.assertEqual(fx.read(md), "m.py:4-m.py:5 m.py:3/m.py:4\n")

    def test_absolute_cite_is_outside(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, SHIFTED)
        other = os.path.join(fx.dir, "elsewhere")
        os.makedirs(other)
        target = os.path.join(other, "abs.py")
        with open(target, "w") as fh:
            fh.write(OLD)
        md = fx.course("c.md", f"{target}:2\n")
        code, cites, _ = fx.classes(md)
        self.assertEqual([c[1] for c in cites], ["OUTSIDE"])

    def test_check_cites_still_resolves_absolute_cite(self):
        # check_cites has always accepted a cite to an existing absolute path
        # (for example a build log outside the snapshot); keep that.
        import check_cites
        fx = Fixture(self)
        target = os.path.join(fx.dir, "log", "notes.md")
        os.makedirs(os.path.dirname(target))
        with open(target, "w") as fh:
            fh.write(OLD)
        md = fx.course("c.md", f"see {target}:2 and a.py:1/b.py:2\n")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = check_cites.main([md, "--root", fx.dir])
        self.assertNotIn("MISSING  " + target.lstrip("/"), out.getvalue())
        self.assertNotIn(f"MISSING  {target}", out.getvalue())
        import citelib
        paths = [m[0] for m in citelib.CITE.findall(open(md).read())]
        self.assertEqual(paths, [target, "a.py", "b.py"])

    def test_dotdot_cite_cannot_escape_roots(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, SHIFTED)
        with open(os.path.join(fx.dir, "esc.py"), "w") as fh:
            fh.write(OLD)
        md = fx.course("c.md", "../esc.py:2\n")
        code, cites, _ = fx.classes(md)
        self.assertEqual([c[1] for c in cites], ["OUTSIDE"])

    def test_crlf_new_file_still_maps(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, SHIFTED.replace("\n", "\r\n"))
        md = fx.course("c.md", "`src/m.py:3`\n")
        code, cites, _ = fx.classes(md)
        self.assertEqual([c[1] for c in cites], ["MOVED"])

    def test_double_colon_and_emoji_are_not_bind(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, OLD)
        md = fx.course("c.md", "ipv6 ::1 and :100: and :+1: done\n")
        code, cites, _ = fx.classes(md)
        self.assertEqual(cites, [])

    def test_write_warns_it_is_one_shot(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, SHIFTED)
        md = fx.course("c.md", "`src/m.py:3`\n")
        _, out = fx.run([md], "--write")
        self.assertIn("once", out)


if __name__ == "__main__":
    unittest.main()


class ListAndRepeatTests(unittest.TestCase):
    """Comma-list cites and short repeated blocks (found on real course updates)."""

    def test_comma_list_every_number_is_classified(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, SHIFTED)
        md = fx.course("c.md", "see (src/m.py:1,3,5-6) and src/m.py:1,5-6 here\n")
        code, cites, _ = fx.classes(md)
        self.assertEqual([(c[1], c[2]) for c in cites],
                         [("MOVED", "3"), ("MOVED", "5"), ("MOVED", "7-8"), ("MOVED", "3")])
        # "5-6 here": a range followed by prose is not taken, and never half-taken as "5"

    def test_comma_list_rewritten_in_place_spacing_kept(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, SHIFTED)
        md = fx.course("c.md", "(src/m.py:1, 3,5)\n")
        fx.run([md], "--write")
        self.assertEqual(fx.read(md), "(src/m.py:3, 5,7)\n")

    def test_comma_list_changed_item_left_alone(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, lines("x", "a", "b", "C", "d", "e", "f"))
        md = fx.course("c.md", "src/m.py:1,3\n")
        code, cites, _ = fx.classes(md)
        self.assertEqual([c[1] for c in cites], ["MOVED", "CHANGED"])
        fx.run([md], "--write")
        self.assertEqual(fx.read(md), "src/m.py:2,3\n")
        self.assertEqual(code, 2)

    def test_number_followed_by_prose_is_not_a_list_item(self):
        fx = Fixture(self)
        fx.code("src/m.py", OLD, SHIFTED)
        md = fx.course("c.md", "src/m.py:1, 4 tests pass\n")
        code, cites, _ = fx.classes(md)
        self.assertEqual(len(cites), 1)
        fx.run([md], "--write")
        self.assertEqual(fx.read(md), "src/m.py:3, 4 tests pass\n")

    def test_lone_repeated_line_is_not_moved_to_another_copy(self):
        # old: a unique line, then `try:`; new: the unique line is gone and `try:` appears far away
        old = lines("alpha", "try:", "beta", "gamma")
        new = lines("one", "two", "try:", "three", "try:", "four")
        fx = Fixture(self)
        fx.code("src/r.py", old, new)
        md = fx.course("c.md", "src/r.py:2\n")
        code, cites, _ = fx.classes(md)
        self.assertEqual(cites[0][1], "CHANGED")

    def test_short_block_of_unique_lines_still_maps(self):
        old = lines("alpha", "unique_call()", "beta")
        new = lines("new0", "unique_call()", "new2")
        fx = Fixture(self)
        fx.code("src/u.py", old, new)
        md = fx.course("c.md", "src/u.py:2\n")
        code, cites, _ = fx.classes(md)
        self.assertEqual(cites[0][1], "SAME")

    def test_check_cites_checks_every_list_number(self):
        import check_cites
        fx = Fixture(self)
        fx.code("src/m.py", OLD)
        md = fx.course("c.md", "src/m.py:1,99\n")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = check_cites.main([md, "--root", fx.old])
        self.assertIn("OUT-OF-RANGE src/m.py:99-99", out.getvalue())
        self.assertEqual(code, 1)
