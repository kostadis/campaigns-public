---
name: prep-reading-copy
description: Gather relevant campaign session prep into an ordered selection manifest, then compile one Markdown reading copy with the bundled script. Use for requests to read all prep in one document or regenerate an existing prep compilation.
---

# Prep reading copy

The skill decides **what belongs and in what order**. The script handles assembly.
Produce a GM reading copy, preserving source prose and status labels. Do not create
new session prep or revise canon as part of this workflow.

## Identify the content

Find the campaign root and read applicable repository instructions. Use the user's
named session or prep document. For “latest” or “last”, inspect the master prep's
contents, revision notes and recent session records: filenames can retain an older
chapter number after reuse. State which session and revision the selection covers.
An existing manifest is a useful baseline, not evidence that its selection remains
complete after the prep changes.

Read the master prep and its scene cards. Follow their references to select material
needed to understand or run this session: locations, stat blocks, handouts, maps,
antagonist strategy and relevant arc notes. Check plain-text references as well as
Markdown links. Avoid recursively pulling in the whole campaign through backlinks.
Include needed `docs/` references when appropriate to the requested reading scope;
record omitted context or unavailable books in the manifest's scope note.

Order for reading: master plan, scenes in playable order, locations/maps, handouts,
mechanics, strategy/background, then deferred or historical material. Adjust this
when grouping an encounter with its supporting files makes reading easier. Select
each source once, keeping player/GM map variants distinct. Include generation code
or VTT adapters only when requested or relevant to the reading scope, usually last.

Preserve draft, proposed, approved, played and deferred distinctions. Add a short
file or section note when needed, especially for superseded scenes and conditional
player handouts. A player-facing handout may have a GM wrapper; the combined document
remains GM-facing. Selection for reading does not promote prep into canon.

## Save the selection

Write a UTF-8 JSON manifest beside the requested output, normally under
`notes/reading_copies/<session>/selection.json`. Paths are relative to the campaign
root passed as `--root`; they are individual files, never globs or directories.
The manifest order is the reading order. Example:

```json
{
  "version": 1,
  "title": "Session 62 — complete prep",
  "snapshot": "2026-11-11",
  "scope": "Current warehouse and road prep; deferred homecoming is separately labeled. Full published module omitted.",
  "sections": [
    {
      "title": "Main plan",
      "files": [
        {
          "path": "notes/session_prep/20261102_chapter_60_all_roads_lead_to_leilon.md",
          "note": "Filename retains Chapter 60; the current revision prepares Session 62."
        }
      ]
    }
  ]
}
```

Required fields: `version: 1`, nonempty `title`, and nonempty `sections`.
Each section needs a `title` and nonempty `files`; each file needs `path`.
Optional fields: top-level `scope` and `snapshot`, section `note`, file `title`
and `note`. All notes are Markdown. Avoid output files and previous compilations
in the selection; they would duplicate entire reading copies.

## Compile and check

Run the bundled script (Python 3.9+, standard library only):

```bash
python3 <skill-dir>/scripts/compile_prep.py \
  --root /path/to/campaign \
  --manifest /path/to/selection.json \
  --output /path/to/ALL_PREP_CONTENT.md
```

Use `--force` to regenerate an existing reading copy. The script rejects missing,
duplicate or out-of-root sources and refuses to overwrite a source or manifest.
It assembles Markdown unchanged, embeds selected images, fences selected code and
links other attachments. It adds contents anchors and source labels. Original
links inside source Markdown remain unchanged; generated source/image links point
to the local source tree relative to the output. Keep that tree available to view
images. This is a local reading copy, not a portable export bundle.

Inspect the generated contents and representative boundaries, confirm the reported
source count, and check that active/deferred labels and selected maps are correct.
Report the manifest and output paths so the selection can be reviewed or rerun.
When new prep is added, update the manifest before recompiling; the script never
discovers additional content. Do not upload, share, or change Drive files unless
the user requests it; use the Google Drive skill for an authorized upload.
