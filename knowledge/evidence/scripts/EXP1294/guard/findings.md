# Check the C14 diagonal labels on a separate sphere (2026-12-19)

The code-15000 label predicts the falling diagonal in all 2,176 interior cells of the independent Metal Ball saved chart. No second code-4700 whole sphere met the check, and no independent, provenance-verified sphere STL was available.

## Keep the exact version labels

Freeze `4700 → rising` and `15000 → falling` from C14 in [labels.json](labels.json). Use the declared display writer code, not the save code. Other codes receive no prediction. Exclude both C14 training hashes. The two C14 training saves and the Metal Ball all have separate file digests. This result repeats a known public cache witness against the frozen C14 labels; it is not a blind first observation of the Metal Ball diagonal.

The read-only inventory covers 1,476 unique SLDPRTs from the three dump fixture folders, the Net 1,000, the Cherry/NIST 250, the five sheet fixtures and four pinned public files. Read the native head in the two labelled writer bins, the [prior controlled pairs](../../EXP1292/pair-results.json.xz) and named controls. A candidate must have one selected configuration, one solid, one untrimmed spherical face and a closed saved chart on its native axes. The named display stream is read only after the native geometry check. Count a diagonal once per interior cell after verifying both triangles and each pole sector. Use a 10 µrad angular address limit and a 10 nm support residual limit.

| Declared display writer | Files | Native whole spheres | Independent complete charts | Exact diagonal label |
| --- | ---: | ---: | ---: | ---: |
| 4700 | 73 | 1 | 0 | Not checked |
| 15000 | 64 | 2 | 1 | 1/1 |

One 4700 file did not satisfy the single-selected-configuration rule. The inventory does not classify that file's sphere eligibility. The other 4700 and 15000 exclusions fail the native solid or untrimmed-face condition.

The [pinned Metal Ball](https://github.com/19Heet/4-Bar-Linkage-Claw-Mechanism/blob/7fbb9d823d9336c1566d5310ea9d011627c3910b/Metal%20Ball.SLDPRT) is `c8d5882c9abda0060f70875b034110314b549168fb22f61a0cd8cb6919920b97`. Its 68 × 34 chart has 4,488 triangles and a maximum angular address residual of 0.075 µrad. The separately read Net 056926, PracticalStudent and pongrobot charts have writer codes 5000, 4100 and 13000. Their diagonals measure rising, rising and falling respectively. These are abstentions under the frozen labels. The known trimmed Fab Academy control fails the native whole-sphere requirement.

## Not checked yet

Only the two C14 training saves among the 62 controlled SolidWorks pairs have a complete native sphere. The Metal Ball corroborates the saved display label for code 15000 only. It has no verified paired SolidWorks STL in this inventory. This check does not determine an export rule, the onset of either diagonal, or a policy at an untested grid size. No atlas ranges change.

Run `reproduce.sh FROZEN_READER EVIDENCE_SCRIPTS FIXTURE_ROOT_OR_FILE...` with reader `7fc7a2ef7e6567f1b3360a39a019e6d87377764b` and the roots and pinned files above. The [inventory](inventory-1.json) repeats byte for byte. No source CAD or mesh data is included.
