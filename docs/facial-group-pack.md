# Optional facial-groom semantic selections in the GNM runtime pack

This is a backward-compatible opt-in export format. It does not create hair,
change existing assets, add binary data to the repository, download weights,
or connect the experimental facial groom to a production scene.

The 21 exact semantic group names (left/right brow and eye exclusions,
jaw/cheek/chin, lip/mouth/nose exclusions) are defined once in
`schema/facial-groom-groups.json`. With the existing SHA-256-verified local
official Body 4.0 source and weights:

```sh
PYTHONPATH=/path/to/official/GNM python tools/export_gnm.py \
  --weights /path/to/gnm_body.npz --license-file /path/to/official/GNM/LICENSE \
  --facial-groom-masks
```

The opt-in flag appends uint8 selection chunks, not raw model weights or
geometry duplicates. Every group is nonempty and binary with the exact
vertex count. The existing `morphstage.gnm.v1` source/weights, complete license,
rig, body and legacy mask contracts remain unchanged. The optional ordered
manifest field `facialGroomGroups` explicitly identifies the extension.
No group is guessed from the aggregate anatomy "brow" channel. Both runtime
loaders and pack preflight reject partial, malformed, undeclared, or
incompatible optional selection data; older packs without the extension
continue to load without any fine facial groups. The extension adds
21 × 37,105 bytes plus alignment to the body pack only.

A loader or structural preflight does not authenticate the model source by
the manifest label alone. As with existing packs, run the verified exporter
and preserve official license notices. The generated optional pack is not
committed by this work. Runtime field names are `facial_groom_groups` in Python
and `facialGroomGroups` in TypeScript, absent for legacy packs. Inspect these
only from the trusted loaded pack. The isolated native facial groom and future
Studio preview can use these exact groups after independent integration and
true asset regression. No native facial hair appearance or safety is inferred
from successful mask decoding.
