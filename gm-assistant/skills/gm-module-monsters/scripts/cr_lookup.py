#!/usr/bin/env python3
"""
cr_lookup.py — deterministic CR table from the 5etools bestiary.

WHY: the obelisk run's hand-built CR table had 28 of 95 rows wrong, and the
boss hierarchy inherited every one. CRs are a lookup, not a judgment: this
script reads them, and the model never types one.

INPUT: a text file, one creature per line:  Name            (any source)
                                            Name | SOURCE   (pinned, e.g. PaBTSO)
Blank lines and lines starting with # are ignored.

OUTPUT: a markdown table (stdout or --out): Monster | CR | Stat block | Notes.
  - `_copy` creatures carry no CR of their own; the chain is followed and the
    row says "X (copy)".
  - A name found in several sources with no pin is reported AMBIGUOUS with every
    candidate listed. It is never resolved silently; pin the source and rerun.
  - A name not found is reported NOT FOUND. Nothing is guessed.

USAGE:
  python cr_lookup.py monsters.txt [--data-dir DIR] [--out monsters_cr_table.md]
  DIR defaults to ~/src/5e-tools-kostadis/data/bestiary
"""
import argparse
import glob
import json
import os
import sys

DEFAULT_DIR = os.path.expanduser("~/src/5e-tools-kostadis/data/bestiary")


def load(data_dir):
    index = {}  # (name.lower(), source.upper()) -> monster dict
    for f in glob.glob(os.path.join(data_dir, "bestiary-*.json")):
        with open(f) as fh:
            for m in json.load(fh).get("monster", []):
                index[(m["name"].lower(), m["source"].upper())] = m
    return index


def cr_of(m, index, chain=None):
    chain = chain or []
    if "cr" in m:
        cr = m["cr"]
        if isinstance(cr, dict):
            cr = cr.get("cr", "?")
        return str(cr), chain
    c = m.get("_copy")
    if c:
        parent = index.get((c["name"].lower(), c["source"].upper()))
        if parent is None:
            return None, chain + [f"{c['name']} ({c['source']}) missing"]
        return cr_of(parent, index, chain + [f"{c['name']} ({c['source']})"])
    return None, chain


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names")
    ap.add_argument("--data-dir", default=DEFAULT_DIR)
    ap.add_argument("--out")
    a = ap.parse_args()

    index = load(a.data_dir)
    if not index:
        sys.exit(f"No bestiary-*.json found in {a.data_dir}")

    rows = ["| Monster | CR | Stat block | Notes |", "|---|---|---|---|"]
    for line in open(a.names):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, _, src = (p.strip() for p in line.partition("|"))
        if src:
            hits = [index[k] for k in index if k == (name.lower(), src.upper())]
        else:
            hits = [m for (n, _), m in index.items() if n == name.lower()]
        if not hits:
            rows.append(f"| {line} | — | — | NOT FOUND |")
            continue
        if len(hits) > 1:
            cands = ", ".join(
                f"{m['source']}={cr_of(m, index)[0]}" for m in hits)
            rows.append(f"| {name} | — | — | AMBIGUOUS: {cands} — pin a source |")
            continue
        m = hits[0]
        cr, chain = cr_of(m, index)
        block = m["source"] if not chain else f"{chain[-1]} *(copy)*"
        note = "" if cr else "no CR in data"
        rows.append(f"| {m['name']} ({m['source']}) | {cr or '—'} | {block} | {note} |")

    text = "\n".join(rows) + "\n"
    if a.out:
        open(a.out, "w").write(text)
        print(f"Wrote {len(rows) - 2} rows to {a.out}")
    else:
        print(text)


if __name__ == "__main__":
    main()
