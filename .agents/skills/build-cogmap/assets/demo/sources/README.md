# Synthetic demo sources

This folder belongs only to the explicit CogMap demo. Do not add user notes here.
Run `refresh.py --demo` to render it in a separate `cogmap-demo/` workspace.

For a real CogMap, put user notes in `cogmap/sources/` and run `refresh.py`
without `--demo`.

## Supported formats

| Extension | How it's chunked |
|-----------|------------------|
| `.md`, `.markdown` | By headings and paragraphs |
| `.txt`, `.text` | Auto-detects prose paragraphs vs. one-entry-per-line notebooks |

Every supported file dropped here becomes a **source**. Use as many files as you
like — one per topic, per notebook, per month, whatever suits you. The filename
becomes the source title, so name them meaningfully.

## Getting dates on the timeline

The visualization is a timeline. To place notes in time, include dates in the
text — any of these are recognized:

- `2025-03-14`
- `March 14, 2025` / `Mar 14`
- `3/14/2025`

Notes without an explicit date are interpolated between their dated neighbours
(in reading order). If a note has only a month/day, the year defaults to the
current year (override with the `COGMAP_DEFAULT_YEAR` env var; legacy
`OSLER_DEFAULT_YEAR` is also accepted). If nothing in the
corpus is dated, the timeline collapses — so add at least a few date anchors.

## Demo content

`sample-notes.txt` is a **synthetic demo** (a research journal on urban mobility).
It is not a template or user content and must remain isolated from real CogMaps.
