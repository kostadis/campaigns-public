"""Module citation resolver: turns "[MODULE SLW §041.25]"-style citations into book units."""
import glob
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

_REF = r"(?P<sec>[0-9a-f]{3})\.(?P<a>\d+)(?:\s*[–-]\s*§?(?:(?P<sec2>[0-9a-f]{3})\.)?(?P<b>\d+))?"
_ITEM_RE = re.compile(
    r"(?:(?<![\w.§-])(?P<mod>\w+)\s+)?§\s*(?:" + _REF + r"|(?P<name>[A-Za-z][^\]\s;,]*))"
    r"|(?<=, )" + _REF.replace("(?P<", "(?P<c_")
)


# a module-looking token: starts upper/digit and has an uppercase letter or a leading digit
_MODULE_TOKEN_RE = re.compile(r"(?=.*[A-Z]|\d)[A-Z0-9][A-Za-z0-9]*")


@dataclass
class Resolution:
    units: list = field(default_factory=list)  # (module, id, text)
    unresolved: list = field(default_factory=list)
    name_only: int = 0


def _load_folder(folder: Path) -> dict:
    out = {}
    pats = sorted(glob.glob(f"{folder}/*.source.json")) + sorted(glob.glob(f"{folder}/*.context.json"))
    for f in pats:
        with open(f, encoding="utf-8") as fh:
            for u in json.load(fh)["units"]:
                out.setdefault(u["id"], u["text"])
    return out


def _checked(folders: dict) -> dict:
    """Raise FileNotFoundError for a module folder with no extracts (or no folder at all)."""
    for m, p in folders.items():
        if not (glob.glob(f"{p}/*.source.json") or glob.glob(f"{p}/*.context.json")):
            raise FileNotFoundError(f"module {m!r}: no *.source.json/*.context.json in {p}")
    return folders


class ModuleUnits:
    def __init__(self, folders: dict):
        self.modules = {str(m): _load_folder(Path(p)) for m, p in folders.items()}

    @classmethod
    def from_refs(cls, campaign_dir: Path):
        campaign_dir = Path(campaign_dir)
        refs = yaml.safe_load((campaign_dir / "config" / "refs.yaml").read_text(encoding="utf-8")) or {}
        mods = [str(m) for m in refs.get("playbooks") or []]
        root = None
        local = campaign_dir / "config" / "refs.local.yaml"
        if local.exists():
            loc = yaml.safe_load(local.read_text(encoding="utf-8")) or {}
            root = (loc.get("roots") or {}).get("homebrew_private")
        root = Path(root or os.environ.get("HOMEBREW_PRIVATE_ROOT") or Path.home() / "src" / "homebrew-private")
        return cls(_checked({m: root / "playbooks" / m for m in mods}))

    @classmethod
    def from_folders(cls, paths):
        return cls(_checked({Path(p).name: Path(p) for p in paths}))

    def _module_token(self, cite, m):
        tok = m.group("mod")
        if not tok or tok == "MODULE":
            return None
        if (
            tok in self.modules
            or cite[: m.start("mod")].endswith("MODULE ")
            or _MODULE_TOKEN_RE.fullmatch(tok)
        ):
            return tok
        return None

    def resolve(self, cite: str) -> Resolution:
        res = Resolution()
        seen = set()
        last_mod = None
        for m in _ITEM_RE.finditer(cite):
            g = m.groupdict()
            if g["name"] or (g["sec"] is None and g["c_sec"] is None):
                res.name_only += 1
                continue
            if g["sec"] is not None:
                sec, a, sec2, b = g["sec"], g["a"], g["sec2"], g["b"]
                mod = self._module_token(cite, m)
                last_mod = mod
            else:
                sec, a, sec2, b = g["c_sec"], g["c_a"], g["c_sec2"], g["c_b"]
                mod = last_mod
            a = int(a)
            if b and (sec2 not in (None, sec) or int(b) < a):
                # reversed (§041.13–12) or cross-section (§041.30–042.2): no unit list is
                # certain, so the whole cite goes to unresolved, never partly resolved
                if cite not in res.unresolved:
                    res.unresolved.append(cite)
                continue
            ids = [f"{sec}.{n}" for n in range(a, int(b) + 1)] if b else [f"{sec}.{a}"]
            for uid in ids:
                if mod and mod not in self.modules:
                    res.unresolved.append(f"{mod}:{uid}") if f"{mod}:{uid}" not in res.unresolved else None
                    continue
                owners = [mod] if mod else [k for k, v in self.modules.items() if uid in v]
                if mod and uid not in self.modules[mod]:
                    owners = []
                if len(owners) != 1:
                    if uid not in res.unresolved:
                        res.unresolved.append(uid)
                    continue
                if (owners[0], uid) not in seen:
                    seen.add((owners[0], uid))
                    res.units.append((owners[0], uid, self.modules[owners[0]][uid]))
        if not (res.units or res.unresolved or res.name_only) and "MODULE" in cite:
            res.name_only = 1  # bare "[MODULE]": names the book, cites no unit
        return res
