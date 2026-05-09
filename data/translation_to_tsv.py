#!/usr/bin/env python3
"""Convert a Bible translation source to KJV-compatible TSV.

Supports two input formats:

  1. scrollmapper/bible_databases JSON: ``{translation, books: [{name, chapters:
     [{chapter, verses: [{verse, text}]}]}]}``.

  2. eBible.org VPL text: lines of ``BOOKCODE C:V text`` (BOOKCODE is a SIL
     3-letter code). Plain UTF-8.

Output is the same 6-column TSV the kjv binary's ``data/generate.awk`` expects:
``BookName \\t Abbr \\t BookNum \\t Chapter \\t Verse \\t Text``.

Book metadata (canonical name, abbreviation, number) is taken from ``kjv.tsv``
so the generated translation is fully compatible with the kjv binary's
in-memory data structures and book-name search.

Usage:
  translation_to_tsv.py <input.json|input.txt> [<kjv.tsv>]

Output goes to stdout. Books not present in the 66-book KJV canon (e.g.
deuterocanonical books in some Catholic translations) are silently dropped.
"""

import json
import os
import re
import sys
import unicodedata

# scrollmapper JSON book names → KJV book names
JSON_NAME_MAP = {
    "I Samuel": "1 Samuel",
    "II Samuel": "2 Samuel",
    "I Kings": "1 Kings",
    "II Kings": "2 Kings",
    "I Chronicles": "1 Chronicles",
    "II Chronicles": "2 Chronicles",
    "I Corinthians": "1 Corinthians",
    "II Corinthians": "2 Corinthians",
    "I Thessalonians": "1 Thessalonians",
    "II Thessalonians": "2 Thessalonians",
    "I Timothy": "1 Timothy",
    "II Timothy": "2 Timothy",
    "I Peter": "1 Peter",
    "II Peter": "2 Peter",
    "I John": "1 John",
    "II John": "2 John",
    "III John": "3 John",
    "Acts": "The Acts",
    "Revelation of John": "Revelation",
    "Psalm": "Psalms",
    "Song of Songs": "Song of Solomon",
    "Canticles": "Song of Solomon",
}

# SIL/UBS 3-letter codes → KJV book names
SIL_NAME_MAP = {
    "GEN": "Genesis", "EXO": "Exodus", "LEV": "Leviticus", "NUM": "Numbers",
    "DEU": "Deuteronomy", "JOS": "Joshua", "JDG": "Judges", "RUT": "Ruth",
    "1SA": "1 Samuel", "2SA": "2 Samuel", "1KI": "1 Kings", "2KI": "2 Kings",
    "1CH": "1 Chronicles", "2CH": "2 Chronicles", "EZR": "Ezra", "NEH": "Nehemiah",
    "EST": "Esther", "JOB": "Job", "PSA": "Psalms", "PRO": "Proverbs",
    "ECC": "Ecclesiastes", "SNG": "Song of Solomon", "ISA": "Isaiah",
    "JER": "Jeremiah", "LAM": "Lamentations", "EZK": "Ezekiel", "DAN": "Daniel",
    "HOS": "Hosea", "JOL": "Joel", "AMO": "Amos", "OBA": "Obadiah",
    "JON": "Jonah", "MIC": "Micah", "NAM": "Nahum", "HAB": "Habakkuk",
    "ZEP": "Zephaniah", "HAG": "Haggai", "ZEC": "Zechariah", "MAL": "Malachi",
    "MAT": "Matthew", "MRK": "Mark", "LUK": "Luke", "JHN": "John",
    "ACT": "The Acts", "ROM": "Romans", "1CO": "1 Corinthians",
    "2CO": "2 Corinthians", "GAL": "Galatians", "EPH": "Ephesians",
    "PHP": "Philippians", "COL": "Colossians", "1TH": "1 Thessalonians",
    "2TH": "2 Thessalonians", "1TI": "1 Timothy", "2TI": "2 Timothy",
    "TIT": "Titus", "PHM": "Philemon", "HEB": "Hebrews", "JAS": "James",
    "1PE": "1 Peter", "2PE": "2 Peter", "1JN": "1 John", "2JN": "2 John",
    "3JN": "3 John", "JUD": "Jude", "REV": "Revelation",
    # Older / alternative codes seen in eBible.org VPL exports.
    "1JO": "1 John", "2JO": "2 John", "3JO": "3 John",
    "EZE": "Ezekiel", "JAM": "James", "JOE": "Joel", "JOH": "John",
    "MAR": "Mark", "NAH": "Nahum", "PHI": "Philippians",
    "SOL": "Song of Solomon",
}


def load_kjv_books(kjv_tsv_path):
    """Return {canonical_name: (name, abbr, number)} from kjv.tsv."""
    books = {}
    with open(kjv_tsv_path, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 3:
                name = parts[0]
                if name not in books:
                    books[name] = (name, parts[1], int(parts[2]))
    return books


_WS_RE = re.compile(r"[ \t   ]+")


def clean_text(text):
    """Normalize whitespace and strip control chars without losing real spaces."""
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\r", " ").replace("\n", " ").replace("\t", " ")
    text = _WS_RE.sub(" ", text)
    return text.strip()


def emit_row(out, name, abbr, num, chapter, verse, text):
    text = clean_text(text)
    if not text:
        return
    # TSV: any embedded tab/newline already squashed by clean_text.
    out.write(f"{name}\t{abbr}\t{num}\t{chapter}\t{verse}\t{text}\n")


def convert_json(path, kjv_books, out):
    """Convert a JSON Bible to TSV.

    Handles two structures:

    - **scrollmapper**: book ``name`` is the English book name (sometimes
      with Roman-numeral or alternate spelling); we map via JSON_NAME_MAP.
    - **getbible.net**: book ``nr`` is a 1–66 canonical Protestant book
      number; ``name`` is in the target language. We use ``nr`` directly
      and look up the canonical KJV name+abbr by number.
    """
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Build {number: (name, abbr)} once for getbible-style lookup.
    by_num = {num: (n, a) for n, (n, a, num) in kjv_books.items()}

    rows = []
    skipped_books = set()
    for b in data["books"]:
        if "nr" in b:
            num = b["nr"]
            if num not in by_num:
                skipped_books.add(f"nr={num} ({b.get('name')})")
                continue
            name, abbr = by_num[num]
        else:
            src = b["name"]
            canonical = JSON_NAME_MAP.get(src, src)
            if canonical not in kjv_books:
                skipped_books.add(src)
                continue
            name, abbr, num = kjv_books[canonical]

        for c in b["chapters"]:
            ch = c["chapter"]
            for v in c["verses"]:
                rows.append((num, ch, v["verse"], name, abbr, v["text"]))

    rows.sort(key=lambda r: (r[0], r[1], r[2]))
    for num, ch, vs, name, abbr, text in rows:
        emit_row(out, name, abbr, num, ch, vs, text)
    if skipped_books:
        sys.stderr.write(
            f"  (skipped non-canonical books: {sorted(skipped_books)})\n"
        )


_VPL_RE = re.compile(r"^([A-Z0-9]{3})\s+(\d+):(\d+)\s+(.*)$")


def convert_vpl(path, kjv_books, out):
    rows = []
    skipped_codes = set()
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            m = _VPL_RE.match(line)
            if not m:
                continue
            code, ch, vs, text = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)
            canonical = SIL_NAME_MAP.get(code)
            if canonical is None or canonical not in kjv_books:
                skipped_codes.add(code)
                continue
            name, abbr, num = kjv_books[canonical]
            rows.append((num, ch, vs, name, abbr, text))

    rows.sort(key=lambda r: (r[0], r[1], r[2]))
    for num, ch, vs, name, abbr, text in rows:
        emit_row(out, name, abbr, num, ch, vs, text)
    if skipped_codes:
        sys.stderr.write(
            f"  (skipped non-canonical codes: {sorted(skipped_codes)})\n"
        )


def main():
    if len(sys.argv) < 2:
        sys.stderr.write(f"Usage: {sys.argv[0]} <input> [<kjv.tsv>]\n")
        sys.exit(1)

    src = sys.argv[1]
    kjv_tsv = (
        sys.argv[2]
        if len(sys.argv) > 2
        else os.path.join(os.path.dirname(__file__), "kjv.tsv")
    )
    kjv_books = load_kjv_books(kjv_tsv)

    if src.endswith(".json"):
        convert_json(src, kjv_books, sys.stdout)
    else:
        convert_vpl(src, kjv_books, sys.stdout)


if __name__ == "__main__":
    main()
