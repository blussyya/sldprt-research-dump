# EXP-2044: Check early feature and face joins in Net (2026-12-21)

All ten code-3400 Net parts in EXP1894 have ordinary selected Config-0 streams, a readable Header2 and a complete first ordinary native Partition with matching saved stream and expanded hashes. The direct replay finds 144 schema-1 literal class declarations immediately followed by the checked preloaded feature-node tag, counted name and feature ID. Each joins exactly to the same name and ID in Header2. The full EXP210 header reader and the separate counted-log read agree in all ten parts.

Thirteen literal records have a strict five-word native FACE_ID_2001 match. Require exact native type, feature, create second, zero fourth word, and one following word. The native FACE must occur in both saved FACE listings reached through the BODY's owning REGION and SHELL rosters. Recheck the literal declared integer payload. Keep all longer layouts outside this rule.

| Literal class | Literal records | Distinct owned faces | Observed native type |
| --- | ---: | ---: | ---: |
| moExtrusion_c | 9 | 261 | 74 |
| moRevolution_c | 1 | 13 | 74 |
| Chamfer_c | 2 | 8 | 72 |
| Fillet_c | 1 | 1 | 72 |

The ten native transmits have 366 owned names. Of these, 283 use five words, 65 use six, 13 use seven, four use twelve and one uses thirteen. Forty-nine longer names have a matching apparent prefix but are withheld. None of the strict positives matches a displaced feature ID or create second. Distinct non-create seconds do not match. Twenty-nine of the 144 literal log records have some event sharing the create second, but none of the 13 positive face-joined records has that tie.

This establishes the scoped join only. It does not identify a general class-to-native-type mapping, choose a current FACE, or transfer the rule to older two-word payloads. No atlas ranges change. Only selected Config-0, Header2 and ordinary Partition payloads are opened.

Run `bash replay-net-independent.sh WORKSPACE [PACKET_DIR]`. The proof stores record identities, offsets, type/class names and digests, not feature names, timestamps or native geometry.
