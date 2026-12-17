#!/usr/bin/env python3
"""Stamp borderless square portraits into circular Roll20 VTT token PNGs.

Matches the canonical campaign token spec:
  - Canvas: 1254 x 1254 RGBA PNG
  - Circular ring: outer_r = 574, inner_r = 536 (38 px thick)
  - Ring colour: #282018 (40, 32, 24, 255)
  - Transparent outside the ring, 4x supersampled anti-aliasing

Usage:
  Single file:
    python3 stamp_token.py INPUT_IMAGE OUTPUT_PNG [--zoom 1.04]

  Batch (TSV with lines: output_filename<TAB>input_path):
    python3 stamp_token.py --manifest PAIRS.tsv --out-dir DIR [--zoom 1.04]
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 1254
OUTER_R = 574
INNER_R = 536
BORDER_RGBA = (40, 32, 24, 255)
SUPERSAMPLE = 4


def build_ring_and_mask() -> tuple[Image.Image, Image.Image]:
    big = SIZE * SUPERSAMPLE
    cx = big // 2

    outer_mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(outer_mask).ellipse(
        (cx - OUTER_R * SUPERSAMPLE, cx - OUTER_R * SUPERSAMPLE,
         cx + OUTER_R * SUPERSAMPLE, cx + OUTER_R * SUPERSAMPLE),
        fill=255,
    )
    outer_mask = outer_mask.resize((SIZE, SIZE), Image.Resampling.LANCZOS)

    inner_mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(inner_mask).ellipse(
        (cx - INNER_R * SUPERSAMPLE, cx - INNER_R * SUPERSAMPLE,
         cx + INNER_R * SUPERSAMPLE, cx + INNER_R * SUPERSAMPLE),
        fill=255,
    )
    inner_mask = inner_mask.resize((SIZE, SIZE), Image.Resampling.LANCZOS)

    ring = Image.new("RGBA", (SIZE, SIZE), BORDER_RGBA)
    ring.putalpha(outer_mask)
    return ring, inner_mask


def stamp_one(
    src: Path,
    dst: Path,
    ring: Image.Image,
    inner_mask: Image.Image,
    zoom: float = 1.04,
) -> None:
    im = Image.open(src).convert("RGBA")
    w, h = im.size
    m = min(w, h)
    im = im.crop(((w - m) // 2, (h - m) // 2, (w + m) // 2, (h + m) // 2))

    fit = int(INNER_R * 2 * zoom)
    im = im.resize((fit, fit), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    off = (SIZE - fit) // 2
    canvas.paste(im, (off, off))

    out = ring.copy()
    out.paste(canvas, (0, 0), inner_mask)
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst, "PNG", optimize=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Stamp portraits into 1254x1254 circular Roll20 tokens.")
    parser.add_argument("src", nargs="?", help="Input portrait image path (single mode)")
    parser.add_argument("dst", nargs="?", help="Output token PNG path (single mode)")
    parser.add_argument("--manifest", help="TSV file of 'output_name<TAB>input_path' rows (batch mode)")
    parser.add_argument("--out-dir", help="Output directory for --manifest mode")
    parser.add_argument("--zoom", type=float, default=1.04, help="Inner-circle fit zoom factor (default: 1.04)")
    args = parser.parse_args(argv)

    pairs: list[tuple[Path, Path]] = []
    if args.manifest:
        if not args.out_dir:
            parser.error("--out-dir is required with --manifest")
        out_dir = Path(args.out_dir)
        for lineno, raw in enumerate(Path(args.manifest).read_text().splitlines(), 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) != 2:
                parser.error(f"{args.manifest}:{lineno}: expected 'output_name<TAB>input_path'")
            out_name, in_path = parts
            pairs.append((Path(in_path), out_dir / out_name))
    else:
        if not args.src or not args.dst:
            parser.error("Provide INPUT_IMAGE OUTPUT_PNG or --manifest PAIRS.tsv --out-dir DIR")
        pairs.append((Path(args.src), Path(args.dst)))

    ring, inner_mask = build_ring_and_mask()
    for src, dst in pairs:
        stamp_one(src, dst, ring, inner_mask, zoom=args.zoom)
        print(f"OK {dst} ({os.path.getsize(dst)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
