# Deny Everything: The Golden Retriever Sofa Cushion Contest

[![make.fun](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/jawaddevisser-coder/makefun-micro-deny-retriever-sofa/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/jawaddevisser-coder/makefun-micro-deny-retriever-sofa/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard)

Entry for the make.fun bounty
[Deny Everything: The Golden Retriever Sofa Cushion Contest](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f).

A golden retriever sits bolt upright and proud in the middle of a teal sofa,
enthroned in the white stuffing of the cushion it has just exploded. Fluff is
everywhere — piled on the seat, spilling onto the rug, still drifting through
the air, worn like a crown, and one incriminating wisp is stuck to the corner
of its mouth. The torn cushion's jagged seam and a loose spring poke out
beside it, the wall pictures hang crooked, and a paw-print trail crosses the
rug. The dog, half-lidded and side-eyeing the viewer, denies everything.

`main.py` is a stdlib-only renderer (no Pillow): it draws bold vector-style
shapes into a 2x supersampled buffer, box-downsamples to 1024x1024, and
writes `/output/entry.png` with `zlib` + `struct`. Fully deterministic.

Run it with:

```sh
python3 -P -s main.py
```
