import re

from render import CITE_RE, Fold, render_blocks


def no_cite(_):
    return []


def test_paragraph_link_gets_fold_after_block():
    def on_link(href, text):
        return Fold("file", "a.md", "<p>body</p>") if href == "a.md" else None

    out = render_blocks("See [the note](a.md) now.", on_link, no_cite)
    assert out.index("</p>") < out.index("<details")
    assert out.count('<details class="bk"') == 1
    assert 'data-kind="file"' in out
    assert re.search(r"<summary>[^<]*a\.md[^<]*</summary>", out)


def test_table_links_fold_after_table():
    md = "| x | y |\n|---|---|\n| [A](a.md) | [A again](a.md) |\n| [B](b.md) | z |\n"
    out = render_blocks(
        md, lambda h, t: Fold("file", h, f"<p>{h}</p>"), no_cite
    )
    tail = out.split("</table>", 1)[1]
    assert tail.count("<details") == 2
    assert "<details" not in out.split("</table>", 1)[0]


def test_cites_in_list_item_fold_inside_item():
    seen = []

    def on_cite(c):
        seen.append(c)
        return [Fold("module", "§001.2", "a"), Fold("module", "§001.3", "b")]

    out = render_blocks("- fight [§001.2–001.3]\n", lambda h, t: None, on_cite)
    assert seen == ["[§001.2–001.3]"]
    li = out.split("<li>", 1)[1].split("</li>", 1)[0]
    assert li.count("<details") == 2


def test_external_and_none_links_plain():
    out = render_blocks(
        "[x](https://example.com/)", lambda h, t: None, no_cite
    )
    assert '<a href="https://example.com/">x</a>' in out
    assert "<details" not in out


def test_read_aloud_not_repeated():
    unit = {"§001.1": "The door is *cold*.", "§001.2": "Other text."}

    def on_cite(c):
        k = c.strip("[]")
        return [Fold("module", k, f'<div class="u"><span class="uid">{k}</span>{unit[k]}</div>')]

    md = "- enter §001.1 and §001.2\n\n> The door is cold.\n"
    out = render_blocks(md, lambda h, t: None, on_cite)
    assert out.count("<details") == 1
    assert "§001.2" in out.split("<details", 1)[1]
    assert "§001.1</summary>" not in out


def test_dedup_by_label_and_no_raw_html():
    out = render_blocks(
        "a [x](a.md) [y](a.md) <b>hi</b>",
        lambda h, t: Fold("file", "a.md", ""),
        no_cite,
    )
    assert out.count("<details") == 1
    assert "<b>" not in out and "&lt;b&gt;" in out


def test_cite_re_forms():
    assert CITE_RE.findall("[§001.2–001.3] and [MODULE p.4] and §00a.12 end") == [
        "[§001.2–001.3]", "[MODULE p.4]", "§00a.12"
    ]


def test_group_hook_gets_block_folds_after_read_aloud_filter():
    def on_cite(c):
        return [Fold("module", "§1", "<p>Shown aloud.</p>"), Fold("module", "§2", "<p>Other.</p>")]

    calls = []

    def group(folds):
        calls.append([f.label for f in folds])
        return [Fold("module", "both", "".join(f.html for f in folds))]

    out = render_blocks("- read [§1, §2]\n\n> Shown aloud.\n", lambda h, t: None, on_cite, group)
    assert calls == [["§2"]]
    assert out.count("<details") == 1 and "<summary>both</summary>" in out


def test_read_aloud_nested_in_list_item_not_repeated():
    on_cite = lambda c: [Fold("module", "§1", "<p>The door is iron &amp; old.</p>")]  # noqa: E731
    out = render_blocks("- **Read aloud:** [§1]\n  > The door is iron & old.\n", lambda h, t: None, on_cite)
    assert "<details" not in out


def test_list_item_folds_before_its_sub_list():
    md = "- parent [a](a.md)\n  - child [b](b.md)\n- next\n"
    out = render_blocks(md, lambda h, t: Fold("file", h, f"<p>{h}</p>"), no_cite)
    parent = out.index("<summary>a.md</summary>")
    assert parent < out.index("<ul>", out.index("parent"))  # before the nested list
    assert out.index("child") < out.index("<summary>b.md</summary>")
