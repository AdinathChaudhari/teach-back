#!/usr/bin/env python3
"""Check that every `path:line` citation in a page or ledger resolves in the real code.

Usage:
    check_cites.py PAGE [--ledger LEDGER] --root DIR [--root DIR ...]

PAGE     An .html page or a .md ledger. HTML tags are stripped before the scan.
--root   A folder to look in (repeat for several; first match wins). Use the
         snapshot of the code you are teaching, for example the `git archive`
         folder, plus any folder that holds your build log.
--ledger Optional verified markdown ledger. When given, every citation on the
         page must also appear in the ledger (basename match is allowed, and a
         `:NNN` shorthand after a full `path:NNN` counts as the same file).

A citation looks like `src/app/store.py:42` or `src/app/store.py:42-47`; a comma list
`src/app/store.py:42,50-52` checks each number.
Known extensions: md py toml json sh yaml jsonl ts js mjs yml (see citelib.py).

Output lines, then a summary `N citations, M bad`:
    BARE          path has no folder, but resolves to exactly one file; use the full path
    MISSING       no root holds that file
    OUT-OF-RANGE  the cited line is past the end of the file
    NOT-IN-LEDGER the page cites a line the ledger never mentions

Exit code: 0 when nothing is bad, 1 otherwise.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from citelib import SCAN, find_file, list_items  # noqa: E402


def read_ledger(path):
    """Return the set of (path, line) pairs the ledger mentions."""
    text = open(path, encoding="utf-8", errors="ignore").read()
    pairs, last = set(), None
    # full path:line pairs, plus shorthand `:NNN` that follows a full pair (same file)
    for m in SCAN.finditer(text):
        if m.group("path"):
            last = m.group("path")
            pairs.add((last, m.group("a")))
            for _txt, la, _lb in list_items(m.group("list") or ""):
                pairs.add((last, la))
        elif last:
            pairs.add((last, m.group("s")))
    return pairs


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Check that every path:line citation in a page resolves in the real code.",
        epilog="Exit code 0 means no bad citations.",
    )
    ap.add_argument("page", help="HTML page or markdown ledger to scan")
    ap.add_argument("--ledger", help="verified markdown ledger; every cite must appear in it")
    ap.add_argument("--root", action="append", required=True, metavar="DIR",
                    help="folder to resolve citations against (repeatable)")
    args = ap.parse_args(argv)

    raw = open(args.page, encoding="utf-8", errors="ignore").read()
    text = re.sub(r"<[^>]+>", "", raw) if args.page.endswith(".html") else raw
    ledger = read_ledger(args.ledger) if args.ledger else None
    roots = [r for r in args.root if os.path.isdir(r)]
    for r in args.root:
        if not os.path.isdir(r):
            print(f"WARNING root not found: {r}", file=sys.stderr)

    found_cites = set()
    for m in SCAN.finditer(text):
        if not m.group("path"):
            continue
        found_cites.add((m.group("path"), m.group("a"), m.group("b") or ""))
        # every number in a comma list (`a.py:12,40-42`) is a citation of the same file
        for _txt, la, lb in list_items(m.group("list") or ""):
            found_cites.add((m.group("path"), la, lb or ""))
    cites = sorted(found_cites)
    bad = 0
    for path, a, b in cites:
        end = int(b or a)
        found, _, bare = find_file(path, roots, allow_outside=True)
        if bare:
            rel = os.path.relpath(found, roots[0])
            print(f"BARE (resolves to {rel}) {path}:{a}")
            bad += 1
        if not found:
            print(f"MISSING  {path}:{a}")
            bad += 1
            continue
        n = sum(1 for _ in open(found, errors="ignore"))
        if ledger is not None and (path, a) not in ledger and not any(
                os.path.basename(lp) == os.path.basename(path) and la == a for lp, la in ledger):
            print(f"NOT-IN-LEDGER {path}:{a}")
            bad += 1
        if end > n:
            print(f"OUT-OF-RANGE {path}:{a}-{end} (file has {n})")
            bad += 1
    print(f"{len(cites)} citations, {bad} bad")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
