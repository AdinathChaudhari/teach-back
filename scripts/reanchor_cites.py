#!/usr/bin/env python3
"""Re-anchor `path:line` citations after the code they point at has changed.

Usage:
    reanchor_cites.py FILE [FILE ...] --pair OLD_ROOT=NEW_ROOT [--pair ...]
                      [--outside DIR ...] [--report PATH.json] [--write]

FILE      Course files to scan: .md ledgers, .html pages, GAPS.md. Citations are
          found in the raw text (HTML included, attributes too) with the shared
          pattern in citelib.py, so `src/app/store.py:42` and `store.py:42-47` count.
--pair    OLD_ROOT=NEW_ROOT, repeatable. A cited path is looked up under the OLD
          roots in order (first match wins, same rule as check_cites.py, with the
          same unique-basename fallback for a bare file name). The new file is
          NEW_ROOT plus the same relative path.
--outside A folder whose files are never touched, for example the build log.
          A cite that resolves there, or under no pair, is OUTSIDE.
--report  Also write the full result as JSON to this path.
--write   Rewrite MOVED citations in place. Without it nothing is written.

Each citation gets one class:
    SAME     the cited line sits at the same number in the new file
    MOVED    the cited line is unchanged but now sits at another number
    CHANGED  the cited line, or any line of a range, was edited or removed, or the
             range no longer maps to a contiguous block
    GONE     the file no longer exists under NEW_ROOT
    OUTSIDE  not under any pair, or under an --outside folder
    BIND     shorthand `:NNN` with no path of its own. Never rewritten; the guessed
             file is the last full-path cite before it in the same file. Expand it
             to a full path, then run again.

Lines are mapped with difflib.SequenceMatcher(None, old, new, autojunk=False) and a
line counts as mapped only inside an 'equal' block. Text is never searched for, so
repeated lines (blank, `)`, `return None`) cannot map to the wrong place.

--write changes only MOVED cites, in one regex pass per file, keeping the path text
exactly as written (a bare name stays bare). CHANGED, GONE, OUTSIDE and BIND stay as
they were: a human or worker re-reads those against the new code.

--write is a once-per-file step: afterwards the cites are NEW line numbers, and the same
--pair would shift them again. To re-check, dry run with --pair NEW_ROOT=NEW_ROOT.

Output: a count per class per file, then the CHANGED, GONE and BIND lists.
Exit code: 0 when CHANGED, GONE and BIND are all empty, 2 otherwise, 1 on a usage error.
"""
import argparse
import difflib
from collections import Counter
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from citelib import SCAN, find_file, list_items  # noqa: E402

CLASSES = ("SAME", "MOVED", "CHANGED", "GONE", "OUTSIDE", "BIND")
# Matched blocks shorter than this many lines must consist of lines unique in both files.
SHORT_BLOCK = 3


class UsageError(Exception):
    pass


def read_lines(path):
    text = open(path, encoding="utf-8", errors="surrogateescape", newline="").read()
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    # Line endings are not content: an LF file and a CRLF file of the same text map 1 to 1.
    return [ln[:-1] if ln.endswith("\r") else ln for ln in lines]


def line_map(old_path, new_path):
    """Map old line number -> new line number (1-based) for lines inside 'equal' blocks."""
    old, new = read_lines(old_path), read_lines(new_path)
    sm = difflib.SequenceMatcher(None, old, new, autojunk=False)
    old_count, new_count = Counter(ln.strip() for ln in old), Counter(ln.strip() for ln in new)
    mapping = {}
    for tag, i1, i2, j1, _j2 in sm.get_opcodes():
        if tag != "equal":
            continue
        # In a short matched block, a line is trusted only when it is unique in both files:
        # a lone `try:` or `return None` can pair with the wrong copy of itself far away.
        short = i2 - i1 < SHORT_BLOCK
        for k in range(i2 - i1):
            line = old[i1 + k].strip()
            if short and (old_count[line] > 1 or new_count[line] > 1):
                continue
            mapping[i1 + k + 1] = j1 + k + 1
    return mapping


class Anchorer:
    def __init__(self, pairs, outside):
        self.pairs = pairs  # list of (old_root, new_root)
        self.outside = [os.path.realpath(d) for d in outside]
        self.maps = {}

    def _is_outside(self, path):
        real = os.path.realpath(path)
        return any(real == d or real.startswith(d + os.sep) for d in self.outside)

    def _map(self, old_file, new_file):
        key = (old_file, new_file)
        if key not in self.maps:
            self.maps[key] = line_map(old_file, new_file)
        return self.maps[key]

    def classify(self, path, a, b):
        """Return (class, new_a, new_b) for a full-path cite."""
        old_roots = [p[0] for p in self.pairs]
        found, root, _bare = find_file(path, old_roots)
        if not found or self._is_outside(found):
            return "OUTSIDE", None, None
        new_root = next(n for o, n in self.pairs if o == root)
        rel = os.path.relpath(found, root)
        new_file = os.path.join(new_root, rel)
        if not os.path.isfile(new_file):
            return "GONE", None, None
        a = int(a)
        b = int(b) if b is not None else a
        if b < a:
            return "CHANGED", None, None
        mapping = self._map(found, new_file)
        new_lines = [mapping.get(n) for n in range(a, b + 1)]
        if None in new_lines or any(
                new_lines[i + 1] != new_lines[i] + 1 for i in range(len(new_lines) - 1)):
            return "CHANGED", None, None
        if new_lines[0] == a:
            return "SAME", a, b
        return "MOVED", new_lines[0], new_lines[-1]


def scan_file(path, anchorer):
    """Return (text, records) for one course file."""
    text = open(path, encoding="utf-8", errors="surrogateescape", newline="").read()
    records, last = [], None
    for m in SCAN.finditer(text):
        lineno = text.count("\n", 0, m.start()) + 1
        if m.group("path"):
            p = m.group("path")
            last = p
            # the head cite, then every number of a comma list, each classified on its own
            items = [(m.group("a"), m.group("b"), False)]
            items += [(la, lb, True) for _t, la, lb in list_items(m.group("list") or "")]
            for a, b, in_list in items:
                cls, na, nb = anchorer.classify(p, a, b)
                cited = a + ("-" + b if b else "")
                rec = {"file": path, "line": lineno, "text": f"{p}:{cited}" + (" (list)" if in_list else ""),
                       "class": cls, "path": p, "cited": cited}
                if cls == "MOVED":
                    rec["new"] = str(na) + ("-" + str(nb) if b else "")
                records.append(rec)
            continue
        else:
            s, t = m.group("s"), m.group("t")
            rec = {"file": path, "line": lineno, "text": m.group(0).lstrip("`"),
                   "class": "BIND", "path": None,
                   "cited": s + ("-" + t if t else ""), "guess": last}
        records.append(rec)
    return text, records


def rewrite(text, anchorer):
    """Rewrite MOVED cites in one regex pass; everything else is copied as it was."""
    def sub(m):
        if not m.group("path"):
            return m.group(0)
        p = m.group("path")

        def one(a, b):
            cls, na, nb = anchorer.classify(p, a, b)
            if cls != "MOVED":
                return a + ("-" + b if b else "")
            return str(na) + ("-" + str(nb) if b else "")
        out = p + ":" + one(m.group("a"), m.group("b"))
        for txt, la, lb in list_items(m.group("list") or ""):
            lead = txt[: len(txt) - len(txt.lstrip())]  # keep ", " or "," exactly as written
            out += "," + lead + one(la, lb)
        return out
    return SCAN.sub(sub, text)


def parse_pair(spec):
    old, sep, new = spec.partition("=")
    if not sep or not old or not new:
        raise UsageError(f"--pair needs OLD_ROOT=NEW_ROOT, got: {spec}")
    return old, new


def run(args):
    pairs = [parse_pair(s) for s in args.pair]
    for o, n in pairs:
        if not os.path.isdir(o):
            raise UsageError(f"old root not found: {o}")
        if not os.path.isdir(n):
            raise UsageError(f"new root not found: {n}")
    for f in args.files:
        if not os.path.isfile(f):
            raise UsageError(f"file not found: {f}")
    anchorer = Anchorer(pairs, args.outside)

    all_records, per_file, texts = [], {}, {}
    for f in args.files:
        texts[f], recs = scan_file(f, anchorer)
        per_file[f] = recs
        all_records.extend(recs)

    print("SUMMARY (cites per class)")
    total = {c: 0 for c in CLASSES}
    for f in args.files:
        counts = {c: 0 for c in CLASSES}
        for r in per_file[f]:
            counts[r["class"]] += 1
            total[r["class"]] += 1
        print(f"  {f}: " + "  ".join(f"{c}={counts[c]}" for c in CLASSES))
    print("  TOTAL: " + "  ".join(f"{c}={total[c]}" for c in CLASSES))

    for cls in ("CHANGED", "GONE", "BIND"):
        items = [r for r in all_records if r["class"] == cls]
        print(f"{cls} ({len(items)})")
        for r in items:
            extra = f"  (guess file: {r['guess']})" if cls == "BIND" else ""
            print(f"  {r['file']}:{r['line']}  {r['text']}{extra}")

    if args.report:
        with open(args.report, "w", encoding="utf-8") as fh:
            json.dump({"counts": total, "cites": all_records}, fh, indent=2)
            fh.write("\n")

    if args.write:
        for f in args.files:
            moved = sum(1 for r in per_file[f] if r["class"] == "MOVED")
            if moved:
                new_text = rewrite(texts[f], anchorer)
                with open(f, "w", encoding="utf-8", errors="surrogateescape", newline="") as fh:
                    fh.write(new_text)
            print(f"WROTE {f}: {moved} moved cites rewritten")
        print("NOTE: --write is for once per course file per update. The file now carries NEW "
              "line numbers; running it again with the same --pair shifts them a second time. "
              "To re-check afterwards, dry run with --pair NEW_ROOT=NEW_ROOT.")

    return 0 if not (total["CHANGED"] or total["GONE"] or total["BIND"]) else 2


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Re-anchor path:line citations after the code changed. Dry run unless --write.",
        epilog="Exit code 0: nothing CHANGED, GONE or BIND. 2: something needs a human. 1: usage error.",
    )
    ap.add_argument("files", nargs="+", metavar="FILE", help="course files to scan")
    ap.add_argument("--pair", action="append", required=True, metavar="OLD=NEW",
                    help="OLD_ROOT=NEW_ROOT (repeatable, first matching old root wins)")
    ap.add_argument("--outside", action="append", default=[], metavar="DIR",
                    help="folder whose files are never touched (repeatable)")
    ap.add_argument("--report", metavar="PATH.json", help="also write the result as JSON")
    ap.add_argument("--write", action="store_true", help="rewrite MOVED cites in place")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return 0 if e.code == 0 else 1
    try:
        return run(args)
    except UsageError as e:
        print(f"usage error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
