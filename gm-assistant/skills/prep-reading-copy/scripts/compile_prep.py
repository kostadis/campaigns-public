#!/usr/bin/env python3
"""Compile an ordered JSON selection into Markdown. Python 3.9+, stdlib only.

Source paths are relative to --root. Markdown source bodies are unchanged.
"""
import argparse
import html
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import quote

IMAGES = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg'}
CODE = {'.py': 'python', '.js': 'javascript', '.json': 'json',
        '.yaml': 'yaml', '.yml': 'yaml', '.txt': 'text', '.css': 'css'}


def required_text(obj, key):
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{key} must be a nonempty string')
    return value


def optional_text(obj, key):
    value = obj.get(key, '')
    if not isinstance(value, str):
        raise ValueError(f'{key} must be a string')
    return value


def label(text):
    """Escape labels for one-line Markdown link text/headings."""
    return html.escape(' '.join(text.split())).replace('[', '&#91;').replace(']', '&#93;')


def relative_url(source, output):
    return quote(os.path.relpath(source, output.parent), safe='/')


def compile_copy(manifest_path, root, output, force=False):
    root = root.resolve(strict=True)
    manifest_path = manifest_path.resolve(strict=True)
    output = output.resolve()
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if not isinstance(manifest, dict) or manifest.get('version') != 1:
        raise ValueError('manifest must be an object with version: 1')
    title = required_text(manifest, 'title')
    scope = optional_text(manifest, 'scope')
    snapshot = optional_text(manifest, 'snapshot')
    sections = manifest.get('sections')
    if not isinstance(sections, list) or not sections:
        raise ValueError('sections must be a nonempty list')

    # Resolve and read everything before creating any output.
    prepared = []
    seen = set()
    for section in sections:
        if not isinstance(section, dict):
            raise ValueError('each section must be an object')
        section_title = required_text(section, 'title')
        section_note = optional_text(section, 'note')
        entries = section.get('files')
        if not isinstance(entries, list) or not entries:
            raise ValueError(f'section {section_title!r} needs a nonempty files list')
        items = []
        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError('each file must be an object with a path')
            path = Path(required_text(entry, 'path'))
            if path.is_absolute():
                raise ValueError(f'source path must be relative to root: {path}')
            source = (root / path).resolve(strict=True)
            if not source.is_relative_to(root):
                raise ValueError(f'source escapes root: {path}')
            if not source.is_file():
                raise ValueError(f'source is not a file: {path}')
            if source in seen:
                raise ValueError(f'duplicate source: {path}')
            seen.add(source)
            if output in {source, manifest_path}:
                raise ValueError('output must not overwrite a source or the selection manifest')
            suffix = source.suffix.lower()
            text = None
            if suffix in {'.md', '.markdown'} or suffix in CODE:
                with source.open(encoding='utf-8', newline='') as handle:
                    text = handle.read()
            file_title = optional_text(entry, 'title')
            note = optional_text(entry, 'note')
            if not file_title and text is not None and suffix in {'.md', '.markdown'}:
                match = re.search(r'^# (.+)$', text, re.MULTILINE)
                file_title = match.group(1).strip() if match else ''
            items.append((source, file_title or source.stem, note, text))
        prepared.append((section_title, section_note, items))

    if output == manifest_path:
        raise ValueError('output must not overwrite the selection manifest')
    if output.exists() and not force:
        raise ValueError(f'output already exists; pass --force to replace it: {output}')
    chunks = [f'# {label(title)}\n\n']
    if snapshot:
        chunks.append(f'Snapshot: {label(snapshot)}\n\n')
    if scope:
        chunks.append(scope + '\n\n')
    chunks.append(
        'GM reading copy. Source status labels, rulings and draft caveats remain in place. '
        'Markdown bodies are unchanged; their original relative links are not rebased. '
        'Use each source link to open a document in its original location. '
        'Maps and attachments reference local files, so keep the source tree available.\n\n'
        '## Contents\n\n')
    index = 0
    for number, (section_title, _, items) in enumerate(prepared, 1):
        chunks.append(f'- [{label(section_title)}](#prep-section-{number})\n')
        for _, file_title, _, _ in items:
            index += 1
            chunks.append(f'  - [{label(file_title)}](#prep-file-{index})\n')
    index = 0
    for number, (section_title, section_note, items) in enumerate(prepared, 1):
        chunks.append(f'\n\n---\n\n<a id="prep-section-{number}"></a>\n\n## {label(section_title)}\n\n')
        if section_note:
            chunks.append(section_note + '\n\n')
        for source, file_title, note, text in items:
            index += 1
            url = relative_url(source, output)
            path = source.relative_to(root).as_posix()
            chunks.append(f'<a id="prep-file-{index}"></a>\n\n### {label(file_title)}\n\n'
                          f'**Source:** [{label(path)}]({url})\n\n')
            if note:
                chunks.append(note + '\n\n')
            suffix = source.suffix.lower()
            if suffix in {'.md', '.markdown'}:
                chunks.append(text)
            elif suffix in IMAGES:
                chunks.append(f'![{label(file_title)}]({url})\n')
            elif text is not None:
                longest = max((len(run) for run in re.findall(r'`+', text)), default=0)
                fence = '`' * max(3, longest + 1)
                chunks.append(f'{fence}{CODE[suffix]}\n{text}\n{fence}\n')
            else:
                chunks.append(f'[Open attachment: {label(source.name)}]({url})\n')
            chunks.append('\n\n---\n\n')

    output.parent.mkdir(parents=True, exist_ok=True)
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='',
                                         dir=output.parent, delete=False) as handle:
            temp_name = handle.name
            handle.write(''.join(chunks))
        os.replace(temp_name, output)
    finally:
        if temp_name and Path(temp_name).exists():
            Path(temp_name).unlink()
    return len(seen)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Campaign/source root')
    parser.add_argument('--manifest', type=Path, required=True, help='Ordered JSON selection')
    parser.add_argument('--output', type=Path, required=True, help='Combined Markdown destination')
    parser.add_argument('--force', action='store_true', help='Replace an existing generated output')
    args = parser.parse_args()
    try:
        count = compile_copy(args.manifest, args.root, args.output, args.force)
    except (OSError, ValueError, TypeError) as exc:
        parser.exit(2, f'error: {exc}\n')
    print(f'Wrote {args.output} ({count} sources)')


if __name__ == '__main__':
    main()
