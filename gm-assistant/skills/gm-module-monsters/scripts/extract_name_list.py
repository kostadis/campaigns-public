#!/usr/bin/env python3
"""
extract_name_list.py: pull a d100 name table out of a PDF into a citable text file.

WHY: names must trace to a book page. The model never retypes a list; this
script reads it, and each output line keeps its d100 number and page.

Handles the Ennead Games "100 ... Names" layout: one or two columns of
"<n>  <Name>" rows. It checks that exactly 1..100 were found and reports gaps
rather than guessing.

USAGE:
  python extract_name_list.py BOOK.pdf --title "100 Dark Elf Names - Female" \
      [--pages 3] --out list.txt
OUTPUT lines:  <n>\t<Name>\t[<title>, p. <page>]
"""
import argparse
import re
import subprocess
import sys

ROW = re.compile(r"(?:^|\s{2,})(\d{1,3})\s{2,}(\S(?:.*?\S)?)(?=\s{3,}\d{1,3}\s{2,}|\s*$)")


def page_text(pdf, page):
    return subprocess.run(
        ["pdftotext", "-layout", "-f", str(page), "-l", str(page), pdf, "-"],
        capture_output=True, text=True, check=True).stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--title", required=True)
    ap.add_argument("--pages", default="3", help="comma list, e.g. 2,3")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    found = {}
    for p in [int(x) for x in a.pages.split(",")]:
        for line in page_text(a.pdf, p).splitlines():
            for m in ROW.finditer(line):
                n, name = int(m.group(1)), m.group(2).strip()
                if 1 <= n <= 100 and n not in found:
                    found[n] = (name.replace("’", "'"), p)
    missing = [n for n in range(1, 101) if n not in found]
    with open(a.out, "w") as fh:
        for n in sorted(found):
            name, p = found[n]
            fh.write(f"{n}\t{name}\t[{a.title}, p. {p}]\n")
    print(f"{a.out}: {len(found)} names" + (f"; MISSING {missing}" if missing else ""))
    if missing:
        sys.exit(1)


if __name__ == "__main__":
    main()
