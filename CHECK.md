# Check

Gate (from RULES.txt): `/output/entry.png` must be a whole PNG or JPEG,
at most 1 MiB (1,048,576 bytes) and at most 1024x1024 pixels.

## Local verification

- Rendered with `python3 -P -s main.py` (grader flags) and visually
  inspected; iterated four times (front fluff mound reduced so legs, hind
  paws and torn cushion ring read clearly; cheek tufts softened; torn
  fabric ring enlarged; spring and mouth wisp added).
- Output: PNG, 1024x1024, well under 1 MiB (see final report for exact
  byte count).
- Grader-style test: entry copied read-only to a scratch dir, run twice as
  user `nobody` with cwd `/`, `MAKEFUN_OUTPUT_DIR` pointing at a writable
  scratch output dir. Both runs exit 0 and produce byte-identical PNGs
  (matching sha256), inside the size/dimension gate.
- Runtime a few seconds per run, far under the 60 s limit.
- Stdlib only (`math`, `os`, `struct`, `zlib`); no network, no assets,
  deterministic output.
