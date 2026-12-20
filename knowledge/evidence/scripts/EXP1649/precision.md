# Literal radius precision on the two refused bores

Both large rims are 16 binary64 steps above their
owning cylinder radius. The exact difference is still
the (2^{-57}) m found by the shape check. This is not
a comparison of rounded distance estimates.

In the source image for body 2, circles attached to
EDGE 110 and EDGE 121 store big-endian radius
`3f6a9fbe76c8b418`. The owning cylinders use
`3f6a9fbe76c8b408`. At this power of two, the distance
between consecutive finite positive words is (2^{-61}) m.
The proof reads the radius bytes from the exact typed
native node spans; it does not reconstruct the words
from printed radii.

Each rim EDGE, adjoining cylinder FACE and shared cap
FACE has a null local tolerance word. BODY 2 stores a
separate 10 nm linear resolution. The observed literal
difference survives exact comparison, even though it
is smaller than that model-level value. Neither read
selects an effective tolerance, explains how the modeler
wrote the unequal radii or authorizes changing them.

Replay just the additional check with the pinned Net
file from `scope.json`:

    file="$(jq -r '.[] | select(.[0] | startswith("580d8676")) | .[0]' scope.json)"
    node check_radius_words.cjs "$READER" "$S" "$NET/$file.sldprt" | cmp - radius-word-proof.json
