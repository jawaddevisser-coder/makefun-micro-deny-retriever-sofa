# Strategy

Judge criteria, in order: (1) golden retriever sitting proudly in exploded
sofa cushion fluff, calmly pretending nothing happened; (2) comedic clarity
at a glance; (3) expressive charm — smug innocence / guilt; (4) one-frame
storytelling; (5) editorial cartoon craft — bold shapes, strong staging,
limited punchy palette, confident line work.

## How the picture answers each criterion

1. **Exactly that scene.** One huge golden retriever, front and centre,
   sitting bolt upright like royalty in a mound of white stuffing on a teal
   sofa. Golden coat, long floppy darker ears, cream muzzle and chest, red
   collar with a gold tag — unmistakably a retriever, unmistakably proud.
2. **Joke at a glance.** The dog is enthroned in the wreckage: stuffing
   piled on the seat, spilling over the edge, drifting through the air,
   heaped on the rug. Nothing else competes for attention.
3. **Smug denial face.** Half-lidded eyes with pupils slid hard sideways
   (the classic side-eye), brows raised in innocence — one higher than the
   other — chin high, tiny off-centre smirk. A wisp of fluff stuck to the
   corner of the mouth and a fluff "crown" on the head sell the guilt.
4. **Storytelling props.** The burst cushion's jagged torn seam rings the
   mound, a loose spring boings out beside the haunch, stitching dashes mark
   the split seam, both wall pictures hang crooked from the blast, and a
   paw-print trail crosses the fluff on the rug.
5. **Craft.** Limited palette (cream wall, teal sofa, golden dog, white
   fluff, one red accent), thick warm-brown outlines, symmetrical throne
   staging, every shape readable at thumbnail size. No text: the face and
   the fluff carry the gag alone.

## Technique

Stdlib-only Python: custom vector primitives (ellipses, polygons, thick
lines, beziers) drawn into a 2048x2048 buffer, 2x2 box-downsampled to
1024x1024 for clean anti-aliased edges, PNG encoded with `zlib`/`struct`.
Deterministic, no assets, no Pillow — safe in the grader's bare Python.
Output goes to `$MAKEFUN_OUTPUT_DIR/entry.png`, else `/output/entry.png`,
else beside the script.
