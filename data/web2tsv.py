#!/usr/bin/env python3
"""Convert WEB(US) complete-bible.json to KJV-compatible TSV format.

Usage: python3 web2tsv.py <input.json> [<kjv.tsv>]

Reads the WEB JSON and outputs TSV to stdout with the same 6-column format
as kjv.tsv: BookName\tAbbr\tBookNum\tChapter\tVerse\tText

Book names, abbreviations, and numbers are taken from kjv.tsv so the
generated data is compatible with the kjv binary's data structures.
"""

import json
import sys
import os


def load_kjv_books(kjv_tsv_path):
    """Extract book name -> (name, abbr, number) mapping from kjv.tsv."""
    books = {}  # name -> (name, abbr, number)
    with open(kjv_tsv_path, "r") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 3:
                name, abbr, num = parts[0], parts[1], int(parts[2])
                if name not in books:
                    books[name] = (name, abbr, num)
    return books


def build_web_to_kjv_map(kjv_books):
    """Build mapping from WEB book names to KJV (name, abbr, number).

    Most names are identical. Known differences:
    - WEB "Acts" -> KJV "The Acts"
    """
    # Start with identity mapping for all KJV names
    mapping = {name: info for name, info in kjv_books.items()}

    # Add WEB-specific name variations
    web_overrides = {
        "Acts": "The Acts",
        "Psalm": "Psalms",
        "Song of Songs": "Song of Solomon",
    }
    for web_name, kjv_name in web_overrides.items():
        if kjv_name in kjv_books:
            mapping[web_name] = kjv_books[kjv_name]

    return mapping


def convert(json_path, kjv_tsv_path):
    kjv_books = load_kjv_books(kjv_tsv_path)
    mapping = build_web_to_kjv_map(kjv_books)

    with open(json_path, "r") as f:
        data = json.load(f)

    # Verify all WEB books are recognized
    web_book_names = set(v["book"] for v in data)
    unrecognized = web_book_names - set(mapping.keys())
    if unrecognized:
        print(
            f"ERROR: Unrecognized WEB book names: {sorted(unrecognized)}",
            file=sys.stderr,
        )
        sys.exit(1)

    # Convert and sort by book number, chapter, verse
    rows = []
    for v in data:
        info = mapping[v["book"]]
        name, abbr, num = info
        rows.append((num, v["chapter"], v["verse"], name, abbr, v["text"]))

    rows.sort(key=lambda r: (r[0], r[1], r[2]))

    for num, chapter, verse, name, abbr, text in rows:
        print(f"{name}\t{abbr}\t{num}\t{chapter}\t{verse}\t{text}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <input.json> [<kjv.tsv>]", file=sys.stderr)
        sys.exit(1)

    json_path = sys.argv[1]
    kjv_tsv_path = (
        sys.argv[2]
        if len(sys.argv) > 2
        else os.path.join(os.path.dirname(__file__), "kjv.tsv")
    )
    convert(json_path, kjv_tsv_path)
