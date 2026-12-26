#!/usr/bin/env python3
"""Running treasure ledger for a campaign.

The origin is <campaign>/docs/treasure/ledger.json (a list of entries).
ledger.md beside it is a replica: rebuilt on every add, never hand-edited.

  treasure.py add    <campaign-dir> <entry.json | ->   validate, append, render, print the delta
  treasure.py render <campaign-dir>                    rebuild ledger.md from ledger.json
  treasure.py show   <campaign-dir>                    print the current totals
  treasure.py check  <entry.json | ->                  validate an entry without writing
  treasure.py amend  <campaign-dir> <id> field=value … fix a label on an entry: source, chapter, note
                                                       (amounts are never amended; correct those with entries)

Entry shape:
  {"chapter": "18", "source": "Mormesk's chest, W12", "direction": "in",   # or "out"
   "note": "optional",
   "items": [{"kind": "coin", "denom": "cp", "qty": 1100},
             {"kind": "gem",  "name": "malachite", "qty": 5, "each_gp": 10},
             {"kind": "art",  "name": "wooden pipe with platinum filigree", "qty": 1, "each_gp": 150},
             {"kind": "magic","name": "Lightbringer", "qty": 1, "holder": "Maela"}]}
kinds: coin, gem, art, item, magic. "out" entries (spent, sold, split, lost) subtract.
A sale is two entries' worth of items in one: the item going out and the coin coming in;
write it as two entries (out the item, in the coin) so each stays one direction.
"""
import datetime, json, pathlib, sys

COIN_GP = {"cp": 0.01, "sp": 0.1, "ep": 0.5, "gp": 1.0, "pp": 10.0}
KINDS = {"coin", "gem", "art", "item", "magic"}
KIND_LABEL = {"gem": "Gems", "art": "Art objects", "item": "Trade goods and other items", "magic": "Magic items"}


def paths(campaign):
    d = pathlib.Path(campaign) / "docs" / "treasure"
    return d, d / "ledger.json", d / "ledger.md"


def load(campaign):
    _, j, _ = paths(campaign)
    return json.loads(j.read_text()) if j.exists() else []


def validate(e):
    errs = []
    if not isinstance(e, dict):
        return ["entry must be an object"]
    if e.get("direction", "in") not in ("in", "out"):
        errs.append("direction must be 'in' or 'out'")
    if not str(e.get("source", "")).strip():
        errs.append("source is required (where it came from, or what it was spent on)")
    items = e.get("items")
    if not items:
        errs.append("items is empty")
    for i, it in enumerate(items or []):
        k = it.get("kind")
        q = it.get("qty")
        if k not in KINDS:
            errs.append(f"item {i}: kind {k!r} not in {sorted(KINDS)}")
        if not isinstance(q, int) or q <= 0:
            errs.append(f"item {i}: qty must be a positive whole number")
        if k == "coin":
            if it.get("denom") not in COIN_GP:
                errs.append(f"item {i}: coin denom must be one of {list(COIN_GP)}")
        else:
            if not str(it.get("name", "")).strip():
                errs.append(f"item {i}: name is required")
            v = it.get("each_gp")
            if v is not None and (not isinstance(v, (int, float)) or v < 0):
                errs.append(f"item {i}: each_gp must be a number >= 0 or left out (unknown value)")
    return errs


def sign(e):
    return -1 if e.get("direction") == "out" else 1


def totals(entries):
    coins = {d: 0 for d in COIN_GP}
    goods = {}  # (kind, name.lower()) -> dict
    for e in entries:
        s = sign(e)
        for it in e["items"]:
            if it["kind"] == "coin":
                coins[it["denom"]] += s * it["qty"]
                continue
            key = (it["kind"], it["name"].strip().lower())
            g = goods.setdefault(key, {"kind": it["kind"], "name": it["name"].strip(), "qty": 0,
                                       "each_gp": it.get("each_gp"), "holder": it.get("holder")})
            g["qty"] += s * it["qty"]
            if it.get("each_gp") is not None:
                g["each_gp"] = it["each_gp"]
            if it.get("holder"):
                g["holder"] = it["holder"]
    goods = {k: v for k, v in goods.items() if v["qty"] != 0}
    return coins, goods


def gp(x):
    x = round(x, 2)
    return f"{int(x):,}" if x == int(x) else f"{x:,.2f}"


def entry_value(e):
    v, unknown = 0.0, False
    for it in e["items"]:
        if it["kind"] == "coin":
            v += it["qty"] * COIN_GP[it["denom"]]
        elif it.get("each_gp") is None:
            unknown = True
        else:
            v += it["qty"] * it["each_gp"]
    return v, unknown


def describe(it):
    if it["kind"] == "coin":
        return f"{it['qty']:,} {it['denom']}"
    q = f"{it['qty']} × " if it["qty"] != 1 else ""
    val = "" if it.get("each_gp") is None else f" ({gp(it['each_gp'])} gp{' each' if it['qty'] != 1 else ''})"
    who = f", held by {it['holder']}" if it.get("holder") else ""
    return f"{q}{it['name']}{val}{who}"


def summary_md(entries):
    coins, goods = totals(entries)
    coin_gp = sum(coins[d] * COIN_GP[d] for d in COIN_GP)
    goods_gp = sum(g["qty"] * g["each_gp"] for g in goods.values() if g["each_gp"] is not None)
    unpriced = [g for g in goods.values() if g["each_gp"] is None and g["kind"] != "magic"]
    out = ["## Party purse now", "",
           "| cp | sp | ep | gp | pp | Coin in gp |", "|---:|---:|---:|---:|---:|---:|",
           "| " + " | ".join(f"{coins[d]:,}" for d in COIN_GP) + f" | **{gp(coin_gp)}** |", ""]
    for k in ("gem", "art", "item", "magic"):
        rows = [g for g in goods.values() if g["kind"] == k]
        if not rows:
            continue
        out += [f"### {KIND_LABEL[k]}", ""]
        for g in sorted(rows, key=lambda g: g["name"].lower()):
            val = "value unknown" if g["each_gp"] is None else (
                f"{gp(g['each_gp'])} gp each, {gp(g['qty'] * g['each_gp'])} gp" if g["qty"] != 1 else f"{gp(g['each_gp'])} gp")
            who = f" · held by {g['holder']}" if g.get("holder") else ""
            out.append(f"- {g['qty']} × {g['name']} — {val}{who}")
        out.append("")
    out.append(f"**Total wealth: {gp(coin_gp + goods_gp)} gp** (coin {gp(coin_gp)} + valuables {gp(goods_gp)})"
               + (f", plus {len(unpriced)} unpriced item(s)" if unpriced else "")
               + ". Magic items are listed but not counted unless they carry a value.")
    for d in COIN_GP:
        if coins[d] < 0:
            out.append(f"\n> ⚠ {d} is negative ({coins[d]:,}): more was spent than recorded. Check the entries.")
    return out


def render(campaign):
    entries = load(campaign)
    _, _, md = paths(campaign)
    out = ["<!-- Generated from ledger.json by gm-treasure/treasure.py. Do not hand-edit; edit ledger.json and re-render. -->",
           "", "# Treasure ledger", ""]
    out += summary_md(entries)
    out += ["", "## Entries", "", "Newest first.", ""]
    for e in reversed(entries):
        v, unk = entry_value(e)
        arrow = "−" if sign(e) < 0 else "+"
        ch = f"Ch. {e['chapter']} · " if e.get("chapter") else ""
        out.append(f"### #{e['id']} · {ch}{e['date']} · {e['source']}  ({arrow}{gp(v)} gp{', some unpriced' if unk else ''})")
        out.append("")
        out += [f"- {arrow} {describe(it)}" for it in e["items"]]
        if e.get("note"):
            out += ["", f"*{e['note']}*"]
        out.append("")
    md.write_text("\n".join(out).rstrip() + "\n")


def read_entry(arg):
    return json.loads(sys.stdin.read() if arg == "-" else pathlib.Path(arg).read_text())


def main(a):
    if len(a) < 2:
        sys.exit(__doc__)
    cmd = a[0]
    if cmd == "check":
        errs = validate(read_entry(a[1]))
        print("\n".join(errs) or "ok")
        sys.exit(1 if errs else 0)
    campaign = a[1]
    if cmd == "add":
        e = read_entry(a[2])
        errs = validate(e)
        if errs:
            sys.exit("refused:\n" + "\n".join(errs))
        entries = load(campaign)
        e.setdefault("direction", "in")
        e.setdefault("date", datetime.date.today().isoformat())
        _, held = totals(entries)
        for it in e["items"]:  # an item going out takes its recorded value if none is given
            if it["kind"] != "coin" and it.get("each_gp") is None:
                known = held.get((it["kind"], it["name"].strip().lower()))
                if known and known["each_gp"] is not None:
                    it["each_gp"] = known["each_gp"]
        e["id"] = max([x["id"] for x in entries], default=0) + 1
        entries.append(e)
        d, j, _ = paths(campaign)
        d.mkdir(parents=True, exist_ok=True)
        j.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n")
        render(campaign)
        v, unk = entry_value(e)
        print(f"Recorded #{e['id']}: {'−' if sign(e) < 0 else '+'}{gp(v)} gp{' (some unpriced)' if unk else ''} — {e['source']}")
        for it in e["items"]:
            print("  " + describe(it))
        print()
        print("\n".join(summary_md(entries)))
    elif cmd == "amend":
        entries = load(campaign)
        e = next((x for x in entries if x["id"] == int(a[2])), None)
        if not e:
            sys.exit(f"no entry #{a[2]}")
        for kv in a[3:]:
            k, _, v = kv.partition("=")
            if k not in ("source", "chapter", "note"):
                sys.exit(f"refused: only source, chapter and note can be amended, not {k!r}")
            if k == "source" and not v.strip():
                sys.exit("refused: source can't be empty")
            print(f"#{e['id']} {k}: {e.get(k, '')!r} -> {v!r}")
            e[k] = v
        paths(campaign)[1].write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n")
        render(campaign)
    elif cmd == "render":
        render(campaign)
        print("rendered")
    elif cmd == "show":
        print("\n".join(summary_md(load(campaign))))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
