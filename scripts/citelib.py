"""Shared citation helpers for check_cites.py and reanchor_cites.py.

One place for the three things both scripts must agree on:

    EXT       the file extensions a citation may end in
    CITE      the full-path pattern `path/to/file.py:42` or `file.py:42-47`
    SHORT     the shorthand `:NNN` that follows a full cite (same file)
    SCAN      CITE and SHORT in one pass, so a scan never double-counts

and the path resolver `find_file`, which looks a cited path up under a list
of roots (first match wins) and falls back to a unique basename for a bare
file name such as `store.py`.

Known extensions: md py toml json sh yaml jsonl ts js mjs yml.
Standard library only.
"""
import os
import re

EXT = r"(?:jsonl|json|toml|yaml|yml|mjs|md|py|sh|ts|js)"
# The first character is never "-", and a leading "/" (an absolute path) only counts at the
# start of a token, so `a.py:2-b.py:3` and `a.py:1/b.py:2` read as two cites each.
_PATH = r"(?:(?<![\w.:/-])/)?[A-Za-z0-9_.][A-Za-z0-9_./-]*\." + EXT

# Full citation: path:line or path:line-line. Groups: path, first, last.
CITE = re.compile(r"(" + _PATH + r"):(\d+)(?:-(\d+))?")

# Shorthand `:NNN` (optionally `:NNN-MMM`) with no path of its own, for
# example "`:420`" or ", :250". Never preceded by a word character, a dot or a colon, nor followed by a
# word character or a colon (so `::1` and `:100:` are not shorthand).
SHORT = re.compile(r"(?<![\w.:])`?:(\d+)(?:-(\d+))?(?![\w:])")

# A comma list after a full cite, `a.py:12,40-42` or `a.py:12, 40`: more lines of the same file.
# A list item is a number or range that is not followed by a word, so "a.py:12, 14 tests" keeps
# only `a.py:12` (the 14 is prose).
_ITEM = r",\s?\d+(?:-\d+)?(?![\w.-]|\s+[A-Za-z])"
LIST = re.compile(r"\s?(\d+)(?:-(\d+))?")

# Both in one pass. Named groups: path, a, b, list for a full cite; s, t for shorthand.
SCAN = re.compile(
    r"(?P<path>" + _PATH + r"):(?P<a>\d+)(?:-(?P<b>\d+))?(?P<list>(?:" + _ITEM + r")*)"
    r"|(?<![\w.:])`?:(?P<s>\d+)(?:-(?P<t>\d+))?(?![\w:])"
)


def list_items(tail):
    """Split a SCAN `list` group (",952, 970-972") into [(" 952"-style text, a, b), ...]."""
    out = []
    for part in tail.split(",")[1:]:
        m = LIST.fullmatch(part)
        if m:
            out.append((part, m.group(1), m.group(2)))
    return out


def find_file(path, roots, allow_outside=False):
    """Resolve a cited path against roots, in order.

    Returns (found, root, bare):
        found  the file path, or None when nothing holds it
        root   the root that holds it (None when not found)
        bare   True when `path` has no folder and was matched by its unique
               basename anywhere under the roots; False for a direct match
    A bare name that matches two or more files is not found.
    With allow_outside=False (re-anchoring) an absolute path or a `..` path that
    climbs out of the roots is never found. check_cites.py passes True, so a cite
    to an existing absolute path still resolves, as it always has.
    """
    if not allow_outside and (os.path.isabs(path) or os.path.normpath(path).split(os.sep)[0] == ".."):
        return None, None, False
    for root in roots:
        p = os.path.join(root, path)
        if os.path.isfile(p):
            return p, root, False
    if "/" not in path:
        hits = [(os.path.join(d, path), root) for root in roots
                for d, _, fs in os.walk(root) if path in fs]
        if len(hits) == 1:
            return hits[0][0], hits[0][1], True
    return None, None, False
