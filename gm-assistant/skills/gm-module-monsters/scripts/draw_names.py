#!/usr/bin/env python3
"""
draw_names.py: draw or blend candidate names from extracted lists, clash-checked.

WHY: the model must not pick syllables or names. This script rolls d100s from a
recorded seed (so the draw can be re-run exactly), builds candidates, and drops
any that clash with campaign canon. The GM then chooses among the survivors.

MODES
  direct: one list (or several pooled):   --a LIST [LIST ...]
  blend:  head of a name from list A + tail of a name from list B:
          --a LIST [...] --b LIST [...]
  generator: a book's part-tables joined by its own d20 format table:
          --parts P1.txt P2.txt --formats "1-10:12,11-16:21,17-18:11,19-20:22"
          (digits are part numbers in join order). Goblin Names and Treefolk
          Names use this. Every part row and the format roll are cited.
  Lists are files written by extract_name_list.py. For real-world lists the
  given name (the first word) is used.

CLASH CHECK: every candidate is compared, case-insensitively, against each
capitalised word in the --canon files. An exact match or edit distance 1 drops
it, and the reason goes in the log. Nothing is fixed silently.

USAGE
  python draw_names.py --a dark_elf_female.txt --count 3 --seed 101 \
      --canon docs/entity_registry.yaml config/party.yaml ... [--min-len 4]
OUTPUT (stdout): one candidate per line:  NAME<TAB>SOURCE CITATION(S)<TAB>rolls
"""
import argparse
import random
import re
import sys

VOW = "aeiouyäöüõāēīūéáóíåæø"
CHUNK = re.compile(rf"[^{VOW}]*[{VOW}]+(?:[^{VOW}]+$)?", re.I)


def load(paths, full=False):
    rows = []
    for p in paths:
        for line in open(p):
            n, name, cite = line.rstrip("\n").split("\t")
            rows.append((int(n), name if full else name.split()[0], cite))
    return rows


def chunks(word):
    c = CHUNK.findall(word)
    return c if "".join(c) == word else [word]


def blend(a, b):
    ca, cb = chunks(a), chunks(b)
    head = "".join(ca[: max(1, len(ca) // 2)])
    tail = "".join(cb[max(1, len(cb) // 2):] or cb[-1:])
    w = (head + tail.lower())
    return w[0].upper() + w[1:]


def lev1(x, y):
    if x == y:
        return True
    if abs(len(x) - len(y)) > 1:
        return False
    if len(x) == len(y):
        diff = [i for i in range(len(x)) if x[i] != y[i]]
        return len(diff) == 1 or (len(diff) == 2 and diff[1] == diff[0] + 1
                                  and x[diff[0]] == y[diff[1]] and x[diff[1]] == y[diff[0]])
    s, l = (x, y) if len(x) < len(y) else (y, x)
    return any(l[:i] + l[i + 1:] == s for i in range(len(l)))


def canon_words(paths):
    words = set()
    for p in paths:
        try:
            for w in re.findall(r"[A-Z][A-Za-z'’\-]{2,}", open(p, errors="ignore").read()):
                words.add(w.replace("’", "'").lower())
        except FileNotFoundError:
            sys.exit(f"canon file missing: {p}")
    return words


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", nargs="+")
    ap.add_argument("--parts", nargs="+", help="generator part tables, in book order")
    ap.add_argument("--formats", help='d20 format table, e.g. "1-10:12,11-16:21"')
    ap.add_argument("--b", nargs="+")
    ap.add_argument("--count", type=int, default=3)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--canon", nargs="+", required=True)
    ap.add_argument("--min-len", type=int, default=4)
    ap.add_argument("--full", action="store_true", help="direct mode: keep the whole name (given + surname)")
    ap.add_argument("--exclude", nargs="*", default=[], help="names already used")
    a = ap.parse_args()

    rng = random.Random(a.seed)
    if not a.a and not a.parts:
        sys.exit("give --a (lists) or --parts with --formats (generator)")
    A = load(a.a, a.full and not a.b) if a.a else None
    B = load(a.b) if a.b else None
    P = [load([x], True) for x in a.parts] if a.parts else None
    F = []
    if P:
        for item in a.formats.split(","):
            rng_s, order = item.split(":")
            lo, _, hi = rng_s.partition("-")
            F.append((int(lo), int(hi or lo), [int(c) - 1 for c in order]))
    canon = canon_words(a.canon)
    used = {x.lower() for x in a.exclude}
    out, tries = [], 0
    while len(out) < a.count and tries < 500:
        tries += 1
        if P:
            d20 = rng.randint(1, 20)
            order = next(o for lo, hi, o in F if lo <= d20 <= hi)
            rolls = [rng.choice(P[i]) for i in order]
            name = "".join(r[1] for r in rolls).lower().capitalize()
            cite = "[" + " + ".join(f"{r[2][1:-1]}, #{r[0]}" for r in rolls) + f"; format d20={d20}]"
            src = " + ".join(r[1] for r in rolls)
        else:
            ra = rng.choice(A)
        if P and B:
            rb = rng.choice(B)
            name = blend(name, rb[1])
            cite = cite[:-1] + f"; blended with {rb[2][1:-1]}, #{rb[0]}]"
            src = f"{src} | {rb[1]}"
        elif P:
            pass
        elif B:
            rb = rng.choice(B)
            name = blend(ra[1], rb[1])
            cite = f"{ra[2][:-1]}, #{ra[0]} + {rb[2][1:-1]}, #{rb[0]}]"
            src = f"{ra[1]} + {rb[1]}"
        else:
            name, cite, src = ra[1], f"{ra[2][:-1]}, #{ra[0]}]", "direct"
        low = name.lower()
        parts = [low] + re.split(r"['\-\s]", low)
        hit = next((c for c in canon for p in parts if len(p) >= 3 and lev1(p, c)), None)
        if len(name) < a.min_len or low in used:
            continue
        near = next((u for u in used for p in parts if len(p) >= 4 and lev1(p, u)), None)
        if near:
            print(f"# DROPPED {name}: one letter from already-used '{near}'", file=sys.stderr)
            continue
        if hit:
            print(f"# DROPPED {name}: clashes with canon word '{hit}'", file=sys.stderr)
            continue
        used.add(low)
        out.append(f"{name}\t{cite}\t{src}")
    if len(out) < a.count:
        print(f"# RUNNING SHORT: only {len(out)} of {a.count}; ask the GM for more names",
              file=sys.stderr)
    print("\n".join(out))


if __name__ == "__main__":
    main()
