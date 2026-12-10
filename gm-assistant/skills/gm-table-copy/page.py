"""The standalone folding page (gm-table-copy page shell).

page() wraps rendered sections in one offline HTML document: a contents strip, Open all /
Close all, fold state remembered in localStorage (keyed by the page title), and print CSS
that prints only the folds left open. module_fold() is the markup for cited book units,
styled by the CSS here.
"""
import html
import json
import re
from typing import NamedTuple

from render import Fold


class Section(NamedTuple):
    id: str
    title: str  # plain text
    html: str  # trusted body markup
    children: list  # [(anchor id, plain-text heading)] for the contents strip


def module_fold(units, with_module: bool = False) -> Fold:
    """One fold holding cited units [(module, id, text)], word for word.

    with_module names each unit "<MODULE> §<id>" (needed when several modules are loaded,
    since the same id can exist in more than one).
    """
    names = [f"{m} §{u}" if with_module else f"§{u}" for m, u, _ in units]
    body = "".join(
        f'<div class="u"><span class="uid">{html.escape(n)}</span>{html.escape(t)}</div>'
        for n, (_, _, t) in zip(names, units)
    )
    lab = ", ".join(names) if len(names) <= 4 else f"{names[0]} … {names[-1]} ({len(names)} units)"
    return Fold("module", f"From the book {lab}", body)


class BookFolds:
    """render_blocks hooks for module citations: on_cite gives one fold per cited unit (so
    read-aloud filtering and de-duplication work unit by unit); group merges a block's unit
    folds into one "From the book" fold at the first one's place. Collects unresolved ids and
    the name-only count across every render it is used for."""

    def __init__(self, mu):
        self.mu = mu
        self.with_module = len(mu.modules) > 1
        self.unresolved: list = []
        self.name_only = 0
        self._unit_of: dict = {}  # per-unit fold label (unique per (module, id)) -> unit

    def on_cite(self, cite: str) -> list:
        r = self.mu.resolve(cite)
        self.name_only += r.name_only
        self.unresolved.extend(u for u in r.unresolved if u not in self.unresolved)
        folds = []
        for unit in r.units:
            f = module_fold([unit], self.with_module)
            self._unit_of[f.label] = unit
            folds.append(f)
        return folds

    def group(self, folds: list) -> list:
        units = [self._unit_of[f.label] for f in folds if f.kind == "module"]
        out, placed = [], False
        for f in folds:
            if f.kind != "module":
                out.append(f)
            elif not placed:
                out.append(module_fold(units, self.with_module))
                placed = True
        return out


_REF_RE = re.compile(r"\[(§[^\]<]+)\]")


def style_refs(body: str) -> str:
    """Style a bracketed [§…] cite left in the text as a small tag (outside tags only)."""
    return "".join(
        part if part.startswith("<") else _REF_RE.sub(r'<span class="ref">\1</span>', part)
        for part in re.split(r"(<[^>]*>)", body)
    )


_DETAILS_RE = re.compile(r"<details(?=[\s>])")


def _with_fold_ids(sid: str, body: str) -> str:
    n = 0

    def tag(_m):
        nonlocal n
        n += 1
        return f'<details id="{html.escape(sid)}-{n}"'

    return _DETAILS_RE.sub(tag, body)


CSS = """
:root{color-scheme:light dark;--bg:light-dark(#f7f6f9,#15131b);--card:light-dark(#fff,#1e1b27);--ink:light-dark(#1d1a24,#ebe8f2);--mute:light-dark(#5d5868,#a9a3b8);--line:light-dark(#dcd8e4,#353042);--vi:light-dark(#4b2a86,#c3a8ff);--q:light-dark(#efe9f8,#2a2438);--bk:light-dark(#faf7ee,#221f18);--bkl:light-dark(#d9cfae,#4a4330);--bad:light-dark(#a3271b,#ff9a8a)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.55 "Alegreya Sans",system-ui,sans-serif}
.wrap{display:grid;grid-template-columns:270px minmax(0,1fr);gap:28px;max-width:1240px;margin:auto;padding:0 max(3vw,14px)}
nav{position:sticky;top:0;align-self:start;max-height:100vh;overflow:auto;padding:22px 0;font-size:14.5px}
nav ul{list-style:none;margin:0;padding:0}nav ul ul{padding-left:12px;margin:2px 0 10px}nav li{margin:3px 0}
nav>ul>li>a{font-weight:700}nav a{color:var(--vi);text-decoration:none}nav a:hover{text-decoration:underline}
main{padding:22px 0 80px;max-width:78ch}
h1{font:700 clamp(28px,4vw,40px)/1.1 Alegreya,Georgia,serif;color:var(--vi);margin:0 0 6px}
.lede{color:var(--mute);margin:0 0 12px}
.bar{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 92%,transparent);backdrop-filter:blur(6px);padding:8px 0;border-bottom:1px solid var(--line);display:flex;gap:8px;flex-wrap:wrap;align-items:center}
button{font:inherit;font-size:15px;min-height:40px;padding:6px 12px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer}
button:focus-visible,summary:focus-visible,a:focus-visible{outline:3px solid var(--vi);outline-offset:2px}
.pb{margin-top:34px}
h2{font:700 30px/1.15 Alegreya,Georgia,serif;color:var(--vi);margin:0 0 6px;padding-top:8px;border-top:3px solid var(--vi)}
h3{font:700 23px/1.2 Alegreya,Georgia,serif;margin:28px 0 6px}
h4{font:700 19px/1.25 Alegreya,Georgia,serif;margin:20px 0 4px}
h3,h4,h2{scroll-margin-top:64px}
p{margin:.45em 0}ul{margin:.35em 0;padding-left:1.25em}li{margin:.35em 0}
blockquote{margin:.5em 0;padding:.5em .9em;background:var(--q);border-left:4px solid var(--vi);border-radius:0 8px 8px 0;font-family:Alegreya,Georgia,serif;font-size:17.5px}
blockquote p{margin:.2em 0}
table{border-collapse:collapse;font-size:15px;display:block;overflow-x:auto;margin:.5em 0}td,th{border:1px solid var(--line);padding:4px 7px;vertical-align:top}
.ref{font-size:13px;color:var(--vi);background:var(--q);border-radius:4px;padding:0 4px;white-space:nowrap}
details.bk{margin:.3em 0 .5em;border:1px solid var(--bkl);border-radius:8px;background:var(--bk)}
details.bk summary{cursor:pointer;padding:4px 10px;font-size:14px;font-weight:700;color:var(--mute);list-style-position:inside}
details.bk[open]>summary{border-bottom:1px solid var(--bkl)}
details.bk[data-kind=missing]>summary{color:var(--bad)}
details.bk[data-kind=cycle]>summary,details.bk[data-kind=played]>summary{font-style:italic;font-weight:400}
details.bk>:not(summary,.u){margin-left:10px;margin-right:10px}
.u{padding:7px 12px;font-family:Alegreya,Georgia,serif;font-size:16px;white-space:pre-wrap;border-bottom:1px dashed var(--bkl)}.u:last-child{border-bottom:0}
.uid{display:block;font:700 12.5px "Alegreya Sans";color:var(--mute)}
code{font-size:.9em}
@media(max-width:900px){.wrap{grid-template-columns:1fr}nav{position:static;max-height:none;padding-bottom:0}}
@media print{nav,.bar{display:none}.wrap{display:block}details:not([open]){display:none}}
"""

_JS = """
const KEY='gm-table-copy:'+%s;
const all=()=>document.querySelectorAll('main details[id]');
let open=[];try{open=JSON.parse(localStorage.getItem(KEY)||'[]')}catch(e){}
for(const id of open){const d=document.getElementById(id);if(d&&d.tagName==='DETAILS')d.open=true}
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify([...all()].filter(d=>d.open).map(d=>d.id)))}catch(e){}};
document.addEventListener('toggle',save,true);
document.getElementById('open').onclick=()=>all().forEach(d=>d.open=true);
document.getElementById('close').onclick=()=>all().forEach(d=>d.open=false);
"""


def page(title: str, sections: list, lede: str) -> str:
    """The standalone document. `title` is plain text; `lede` and section html are trusted markup.

    Every <details> in a section gets the stable id "<section id>-<n>" (document order), so the
    fold state saved in localStorage survives a rebuild that does not move folds.
    """
    e = html.escape
    nav = "".join(
        f'<li><a href="#{e(s.id)}">{e(s.title)}</a><ul>'
        + "".join(f'<li><a href="#{e(h)}">{e(n)}</a></li>' for h, n in s.children)
        + "</ul></li>"
        for s in sections
    )
    body = "\n".join(
        f'<section class="pb" id="{e(s.id)}"><h2>{e(s.title)}</h2>\n{_with_fold_ids(s.id, s.html)}</section>'
        for s in sections
    )
    # json.dumps yields a JS string literal; escape "</" so it cannot close the script
    key = json.dumps(title).replace("</", "<\\/")
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}: table copy</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Alegreya:wght@500;700&family=Alegreya+Sans:wght@400;500;700&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body><div class="wrap"><nav aria-label="Contents"><ul>{nav}</ul></nav><main>
<h1>{e(title)}</h1>
<p class="lede">{lede}</p>
<div class="bar"><button id="open">Open all</button><button id="close">Close all</button></div>
{body}
</main></div>
<script>{_JS % key}</script></body></html>"""
