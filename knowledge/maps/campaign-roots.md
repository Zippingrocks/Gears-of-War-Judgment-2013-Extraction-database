# Campaign and Map Roots

A complete retail campaign-to-package graph has not yet been promoted into curated evidence. The repository therefore does not publish an invented chapter list.

Current high-confidence map-family anchors are University and Museum. Their successful reconstructions demonstrate that a visual level is assembled from many packages, placements, and shared assets rather than a single self-contained map file.

Observed package suffixes help seed discovery:

| Suffix | Observed role |
| --- | --- |
| `_P` | persistent/root streaming package; may also own assets and placements |
| `_M` | main static/environment geometry |
| `_S` | support, dynamic, gameplay, or FX content |
| `_A` | auxiliary, action, audio, encounter, or volume-like content |
| `_LOC_INT` | localization companion, not first-pass geometry |

These roles are observations, not universal grammar. The correct closure algorithm starts at a selected root, follows native package/object references, records every loaded package, and then classifies what each package contributes.
