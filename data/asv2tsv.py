#!/usr/bin/env python3
"""Convert eBible.org ASV VPL (verse-per-line) txt to KJV-compatible TSV.

Usage: python3 asv2tsv.py <input.txt> [<kjv.tsv>]

Reads eng-asv_vpl.txt and outputs TSV to stdout with the same 6-column
format as kjv.tsv: BookName\tAbbr\tBookNum\tChapter\tVerse\tText

Book names, abbreviations, and numbers are taken from kjv.tsv so the
generated data is compatible with the kjv binary's data structures.

VPL txt format (one line per verse):
    BOOKCODE CH:VS text...<trailing space>\n

Preserves [bracketed] translator interpolations (per RESEARCH.md Pitfall 5).
Strips trailing whitespace from the verse text (per RESEARCH.md Pitfall 6).
Fails loudly on unknown BOOKCODE or malformed line.
"""

import os
import re
import sys


# 3-letter VPL book codes → KJV book names (canonical source: kjv.tsv).
CODE_TO_KJV = {
    "GEN": "Genesis", "EXO": "Exodus", "LEV": "Leviticus", "NUM": "Numbers",
    "DEU": "Deuteronomy", "JOS": "Joshua", "JDG": "Judges", "RUT": "Ruth",
    "1SA": "1 Samuel", "2SA": "2 Samuel", "1KI": "1 Kings", "2KI": "2 Kings",
    "1CH": "1 Chronicles", "2CH": "2 Chronicles", "EZR": "Ezra", "NEH": "Nehemiah",
    "EST": "Esther", "JOB": "Job", "PSA": "Psalms", "PRO": "Proverbs",
    "ECC": "Ecclesiastes", "SOL": "Song of Solomon", "ISA": "Isaiah",
    "JER": "Jeremiah", "LAM": "Lamentations", "EZE": "Ezekiel", "DAN": "Daniel",
    "HOS": "Hosea", "JOE": "Joel", "AMO": "Amos", "OBA": "Obadiah",
    "JON": "Jonah", "MIC": "Micah", "NAH": "Nahum", "HAB": "Habakkuk",
    "ZEP": "Zephaniah", "HAG": "Haggai", "ZEC": "Zechariah", "MAL": "Malachi",
    "MAT": "Matthew", "MAR": "Mark", "LUK": "Luke", "JOH": "John",
    "ACT": "The Acts", "ROM": "Romans", "1CO": "1 Corinthians",
    "2CO": "2 Corinthians", "GAL": "Galatians", "EPH": "Ephesians",
    "PHI": "Philippians", "COL": "Colossians", "1TH": "1 Thessalonians",
    "2TH": "2 Thessalonians", "1TI": "1 Timothy", "2TI": "2 Timothy",
    "TIT": "Titus", "PHM": "Philemon", "HEB": "Hebrews", "JAM": "James",
    "1PE": "1 Peter", "2PE": "2 Peter", "1JO": "1 John", "2JO": "2 John",
    "3JO": "3 John", "JUD": "Jude", "REV": "Revelation",
}

# Strict VPL line grammar: BOOKCODE CH:VS text
# BOOKCODE is 3 chars from [A-Z0-9] (allows codes like 1SA, 2CO, 1KI, 3JO).
VPL_RE = re.compile(r"^([A-Z0-9]{3})\s+(\d+):(\d+)\s(.*)$")


def load_kjv_books(kjv_tsv_path):
    """Extract book name -> (name, abbr, number) mapping from kjv.tsv.

    Identical to web2tsv.py.load_kjv_books().
    """
    books = {}
    with open(kjv_tsv_path, "r") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 3:
                name, abbr, num = parts[0], parts[1], int(parts[2])
                if name not in books:
                    books[name] = (name, abbr, num)
    return books


def convert(vpl_path, kjv_tsv_path):
    kjv_books = load_kjv_books(kjv_tsv_path)

    # Validate every CODE_TO_KJV target exists in kjv.tsv.
    missing = [kjv_name for kjv_name in CODE_TO_KJV.values() if kjv_name not in kjv_books]
    if missing:
        print(f"ERROR: CODE_TO_KJV targets missing from kjv.tsv: {missing}", file=sys.stderr)
        sys.exit(1)

    rows = []
    with open(vpl_path, "r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, start=1):
            line = line.rstrip("\n")
            if not line:
                continue
            m = VPL_RE.match(line)
            if not m:
                print(f"ERROR: asv.txt line {lineno}: does not match VPL grammar: {line!r}", file=sys.stderr)
                sys.exit(1)
            code, ch, vs, text = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)
            if code not in CODE_TO_KJV:
                print(f"ERROR: asv.txt line {lineno}: unknown BOOKCODE {code!r}", file=sys.stderr)
                sys.exit(1)
            name = CODE_TO_KJV[code]
            _, abbr, num = kjv_books[name]
            # Preserve [bracketed] interpolations (RESEARCH Pitfall 5) —
            # only strip trailing whitespace (RESEARCH Pitfall 6).
            text = text.rstrip()
            rows.append((num, ch, vs, name, abbr, text))

    rows.sort(key=lambda r: (r[0], r[1], r[2]))
    for num, ch, vs, name, abbr, text in rows:
        print(f"{name}\t{abbr}\t{num}\t{ch}\t{vs}\t{text}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <input.txt> [<kjv.tsv>]", file=sys.stderr)
        sys.exit(1)
    vpl_path = sys.argv[1]
    kjv_tsv_path = (
        sys.argv[2]
        if len(sys.argv) > 2
        else os.path.join(os.path.dirname(__file__), "kjv.tsv")
    )
    convert(vpl_path, kjv_tsv_path)
