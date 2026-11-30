# Next Questions

> **2026-09-14 current-state correction — EXP-042–046:** Read [the v0.4.8 format report](../v0.4.8/README.md) before using the historical conclusions below. Block2 describes triangle strips, not CAD loops; Block1 annotates strip edges and links exactly to downstream edge IDs. The predecessor array is always present on the tested corpus. A third byte array and a forward metadata grammar are now recorded. `parser/v0.2` implements the verified read-only path. Old text is retained as evidence, not current guidance.

## NQ-030: Decode the optional scalar arrays and remaining surface records

**Status/date:** Answered, 2026-11-05 (EXP-091). The two arrays are per-vertex surface parameters,
conventionally `(u,v)`. Direct evaluation covers 6 controlled cone, sphere and B-surface faces and
6,924 vertices; swapping the arrays fails by millimetres to metres. The same layout occurs on
other surface tags, which were counted but not individually evaluated.
Evidence: [EXP-091](evidence/2026-11-05_v0.5-EXP091.md).

## NQ-031: Obtain a discriminating nonzero Block3 sample

**Status 2026-11-23 (EXP-109)**: The strip-control part is narrowed. A face's first Block3 control
byte is 1 on exactly the faces with any nonzero Block3 byte, and later control bytes are all 4 or
all 0 per file among those faces (0 only below DisplayLists 17000). The 12 tangent 0/0 edges all
touch a B-spline face. Still open: what byte 4 against byte 0 means, since nothing in the strips
separates them. Blind-checked the same day.

**Status/date:** Answered, 2026-11-05 (EXP-088). The expanded sample has 30,713 nonzero Block3
bytes in 27 files. Byte 1 marks smooth or nearly smooth face-edge uses in the joined subset, byte 2
marks joined open boundaries, and byte 4 occurs only at strip-control positions. The exact strip
control meaning and tangent 0/0 exceptions remain open.

## NQ-032: Decode raw edge-type families and following object records

**Status 2026-11-23 (EXP-108)**: The type numbers are answered. Each is the native edge's curve
class; 480xx = 48000 + 16 × class + j, with j=1 tangent, 0 sharp, 2 one fin and -1 a whole-file
variant. The 300x and 480xx dialects follow the DisplayLists version. Blind-checked. Still open:
the record after the edge table, past its first field (a persistent-id string for the face).

**Status/date:** Narrowed, 2026-11-05. The native B-rep now supplies exact edge curves and joins
them to Block1 IDs, but the display record's numeric 300x/480xx type families and the variable
serialization after its edge table are still unnamed. Native geometry does not by itself prove the
meaning of those display-only values.

## NQ-033: Validate container and body/configuration scoping

**Status 2026-11-23**: The geometry selection is in the converter (EXP-098, with its tie-breakers
blind-checked in EXP-102 and EXP-106). The duplicate-stream rule isn't: the reader keeps the first
copy of a name instead of rejecting conflicts. The container directory itself has no duplicate
names (EXP-112), so this only matters for the scan fallback.

**Status/date:** Partly answered, 2026-11-05. CRC validation is implemented (EXP-057 and the
2026-09-26 parser follow-up), node IDs are scoped per body (EXP-085), and ModelHeader selects the
active configuration where present (EXP-084). EXP-094 selects one conversion geometry in every
file without ModelHeader from display face count and analytic bounds. EXP-095 finds no valid
duplicate names in 7,374 modern streams and defines a conservative reader policy: coalesce only
identical payloads and reject conflicts. Implementation remains open.

## Audited current queue — 2026-11-05

The entries below still need evidence or implementation. The long queue after this table is kept as
research history; its old `Active` and `Ready` labels are not the current priority order.

| Work possible with the current corpus | What remains |
|---|---|
| NQ-031 remainder | What Block3's strip-control byte 4 means against byte 0 (EXP-109 narrowed the rest). |
| NQ-032 remainder | Decode the record after the edge table past its persistent-id string (EXP-108 answered the type numbers). |
| NQ-033 remainder | Implement EXP-095's duplicate-stream rule; the selection is in the converter (EXP-098). |
| NQ-016 / NQ-051 | Separate the remaining off-surface display vertices from tessellation and mesh-quality effects. |
| NQ-044 remainder | The bounds tail's cone cosine value, which files store cones, and words +96 and +100 (EXP-110). |
| NQ-046 remainder | Explain the one broader envelope and the eight readable post-13000 omissions. EXP-093 explains the older absence with a version-13000 introduction boundary. |
| NQ-048 remainder | Find a nonzero LocalBodies section tail; EXP-096 decodes the entry flag as excluded from the lightweight permanent body set. |
| NQ-057 / NQ-058 | Diagnose the remaining triangulation failures and `2f121983` evidence; converter changes stay outside this branch. |
| NQ-059 | Replace dimension-placement scans with bounded layouts. |
| NQ-060 remainder | Settle whether the History stamp is Created or a first touch, and recheck sketches against the SW2011 log (EXP-111 found both records). |
| NQ-062 | Find how the three per-file signatures follow from the 4-byte key. |
| NQ-063 | Decode the 4 bytes at the ZIP time/date position of each stream header. |
| NQ-064 | Map the filler and the bytes after the real end record; check the directory on assemblies and drawings. |
| NQ-065 | Check head_back's four T-limit blends (1.48e-8 to 1.54e-8 m) within about 1 µm of the T point; `3c4752f1`'s touching-end edges are the same limit (EXP-120). Decide how the converter reports an undetermined stretch. |
| NQ-066 | Explain why no section of head_back's fitted blend passes near both of edge 844's vertices (5.7e-7 m); check edge 825. |
| NQ-067 | Answered by EXP-122 (two converter errors); commit the two fixes once their sweeps pass. |
| NQ-068 | Count the gap at intersection-edge ends the way a pinned SP_CURVE end is now counted. |
| NQ-069 | Answered for time (EXP-119); what's left over the bar is NQ-076 and NQ-077. |
| NQ-070 | Retime `3c4752f1`, `0d68d32d` and `d799e9a3` since EXP-119's stop-test fix; make the dense check cheaper if still needed. |
| NQ-071 remainder | Find where the 190 faces of the 140-byte layout keep their IDs, if anywhere; the 2025/2026 layout is read (EXP-116). |
| NQ-074 | Name the low 16 bits of bounds word +100 (they group faces by feature) and find how the cone cosine is computed. |
| NQ-075 | Find where the display's ids part from the native node ids in `f666f342` (0, −1, +1) and head_back 2013 (0 to −44); check offset 82 of the legacy tail as the face id in every pre-2014 file. |
| NQ-076 | Decode Parasolid's blend u (v's start is the spine sense, EXP-121), then map head_face's three diagonal blend-to-blend edges. |
| NQ-078 | Answered by EXP-125 (11180 is 9.65e-9 m; blend 15483's rows are inside the bar; contact edges inherited the row's error, fixed in e67a7d4). The row check inside `blendSurface` is EXP-127 (converter 78cfd94): faces 2664 and 13194's rows were up to 5.8e-7 m across the contact, now 8.7e-9 m except within about 2.3 µm of the T limit. |
| NQ-077 | The two blend surfaces are within 9.8e-9 m radially (EXP-123, 126; converter 78cfd94). Their rows are within the bar inside the face except one spot at 1.0355e-8 m next to support 4589's knot-range edge (EXP-127 blind check). The reported 1.09e-7 m is the fit's margin past vertex 2017, where the spine is pinned at a T point 2.2 µm off the exact spine and the rows are about 1e-6 m off. Left: that spot, the T end, six intersection edges at 1e-8 to 1.2e-7 m, and the 1.83e-5 m edge gap. |

| Blocked on a discriminating file or SolidWorks save | Needed input |
|---|---|
| NQ-035 | A legitimate face record with zero normals. |
| NQ-042 | A declaration whose constant trailing bytes vary. |
| NQ-055 | A part containing XT types 85, 87, 88 or 89. |
| NQ-056 | Controlled saves with rebuild, redraw and tessellation options varied separately. |

---

Historical queue follows; use the dated resolution notes and current handoff when prioritizing.

Operational research queue for the SLDPRT reverse-engineering project.

This is not the same as `OPEN_QUESTIONS.md`. Open questions describe broad unknowns. Next questions are concrete, experiment-driving questions that can be answered, falsified, or retired.

Each entry should include:

```text
Status:
Depends on:
If answered:
Will eliminate or constrain:
Evidence to archive:
Last updated:
```

Statuses:

- `Active`: current research priority.
- `Ready`: well-formed and ready to run.
- `Blocked`: requires missing tooling, data, or manual review.
- `Deferred`: valid, but not next in sequence.
- `Answered`: resolved by evidence; link experiment and conclusion.
- `Retired`: no longer useful because direction changed or premise failed.

---

## NQ-001: Can Block 1 Be Parsed By A Finite-State Grammar Over Observed Section Forms?

> **Correction, 2026-09-14 (EXP-042–046):** The corpus grammar is decoded as length-delimited strip-edge annotation sections; no inferred finite-state language is needed for these records. Evidence: [v0.4.8 report](../v0.4.8/README.md).

**Status**: Retired by EXP-042–046. Block1 has a bounded strip-edge annotation grammar.

**Depends on**: EXP-006, EXP-007

**If answered**: Tests whether Block 1 can be described by observed section forms without assigning semantics to `VALUE` tokens.

**Will eliminate or constrain**: OQ-001, OQ-001A, OQ-002, OQ-004, OQ-010, OQ-011; ASM-003.

**Evidence to archive**: Segment token sequences by face, observed section forms, accepted/rejected form cases, per-file exception tables.

**Last updated**: 2026-06-27

---

## NQ-002: Do ONE-Delimited Block 1 Segment Lengths Correlate With Block 2 Loop Vertex Counts?

**Status**: Answered by EXP-013/016 and superseded by the decoded strip grammar.

**Depends on**: EXP-004, EXP-006, EXP-007

**If answered**: Tests whether ONE-delimited segments are structurally paired with Block 2 loop entries beyond count equality.

**Will eliminate or constrain**: ASM-003, OQ-002, OQ-005 from branch-local notebook, OQ-010.

**Evidence to archive**: CSV/table with face id, vertex count, Block 2 decoded counts, ONE segment lengths, token-class histograms, mismatches.

**Last updated**: 2026-06-27

---

## NQ-002A: Does `len = 2 * loopSize - 2` Hold Across The Full Archived Corpus?

**Status**: Answered

**Depends on**: EXP-004, EXP-009, EXP-011

**Answer**: This formula has been verified as INV-017 (Verified Structural Invariant). For every ONE-delimited section, `sectionBodyTokenCount = Block2[i] - 1`, which is equivalent to `len = 2 * loopSize - 3`. Verified across 8,763/8,763 sections (100%) across 8 files by EXP-013, with independent reproduction by EXP-016.

**Note on INV-012 equivalence**: The original INV-012 formula `len = 2 * loopSize - 2` was found to be incorrect (off by +1). The correct equivalent is `len = 2 * loopSize - 3`. See INV-012 correction note for details.

**Evidence archive**: `knowledge/evidence/2026-06-27_v0.4.0-invariant-validation.md`, `knowledge/evidence/2026-07-10_v0.4.2-stress-test.md`, `knowledge/evidence/2026-07-10_v0.4.2a-independent-parser.md`

**Will eliminate or constrain**: OQ-001, OQ-001A, OQ-002, ASM-003.

**Evidence to archive**: Raw table with file name, face id, Block 2 loop size, observed Block 1 section length, formula result, and mismatch count.

**Last updated**: 2026-06-27

---

## NQ-003: Are SMALL Tokens In GEAR Structurally Localized?

**Status**: Retired by EXP-042–046. `SMALL` was an analysis threshold over edge IDs, not a format class.

**Depends on**: EXP-006

**If answered**: Determines whether SMALL values are a rare grammar production, a file/model-specific feature, or an artifact of the token threshold.

**Will eliminate or constrain**: OQ-005, ASM-004.

**Evidence to archive**: List of faces containing SMALL tokens, token positions, surrounding token windows, section ids if available, face vertex counts, Block 2 loop counts.

**Last updated**: 2026-06-27

---

## NQ-004: Are `LARGE LARGE` Boundary Patterns A Distinct Block 1 Production?

**Status**: Retired by EXP-042–046. `LARGE LARGE` was an accidental pattern among edge IDs.

**Depends on**: EXP-006

**If answered**: Determines whether `LARGE LARGE` near segment/block boundaries is grammar, terminator-like structure, or incidental adjacency.

**Will eliminate or constrain**: OQ-003, OQ-004, OQ-010, ASM-004.

**Evidence to archive**: All `LARGE LARGE` occurrences by file/face/segment, boundary classification, preceding/following token windows, relation to Block 2 loop index.

**Last updated**: 2026-06-27

---

## NQ-004A: Can The Property-Table Falsification Evidence Be Reproduced And Archived?

**Status**: Retired. The property-table hypothesis predates the edge-ID mapping and is no longer a live format claim.

**Depends on**: EXP-010, FH-013

**If answered**: Replaces today's handoff-only property-table falsification with reproducible project-wide evidence.

**Will eliminate or constrain**: OQ-003A, ASM-004, future VALUE hypotheses.

**Evidence to archive**: Raw script output for random-base controls, frequency-bias analysis, delimiter-artifact analysis, exact command/script, corpus size, files analyzed, and numeric results.

**Last updated**: 2026-06-27

---

## NQ-005: Can DisplayLists `[1,1]` Section Maps Be Completed For TOP And DEKOR?

**Status**: Retired. Later sequential readers recover the complete display records and their stream boundaries.

**Depends on**: EXP-008

**If answered**: Completes the current section-count corpus and tests whether BOTTOM/GEAR section behavior generalizes.

**Will eliminate or constrain**: OQ-008, ASM-005, INV-014 confidence level.

**Evidence to archive**: Section offsets, sizes, face counts per section, string/class-name hits, candidate marker counts, parsed face counts for TOP and DEKOR.

**Last updated**: 2026-06-27

---

## NQ-006: Can The Section-0 Contradiction Be Resolved By Byte-Level Re-Audit?

**Status**: Retired. The section-0 contradiction belonged to the superseded marker scanner.

**Depends on**: EXP-008 raw section-map output, branch-local section audit scripts.

**If answered**: Resolves the documented inconsistency where one note says Section 0 has no face markers while another records GEAR Section 0 with 4 faces.

**Will eliminate or constrain**: INV-014, OQ-008, ASM-005.

**Evidence to archive**: Raw section map for BOTTOM and GEAR, exact Section 0 offset/range, face-marker offsets inside or outside Section 0.

**Last updated**: 2026-06-27

---

## NQ-007: Can R0/R1 Position-Normal Evidence Be Reproduced And Archived?

**Status**: Answered by the later raw array checks and native-surface joins (EXP-042, EXP-045, EXP-074).

**Depends on**: Locating or recreating the R0/R1 comparison script/output.

**If answered**: Upgrades INV-003 from handoff-supported documentation to project-wide reproducible evidence.

**Will eliminate or constrain**: Any remaining ambiguity about position vs normal record interpretation.

**Evidence to archive**: Script name, input files, vector-length statistics, equality statistics, min/max component ranges, model/face counts.

**Last updated**: 2026-06-27

---

## NQ-009: Does Correcting The EXP-023/024 Block1->Block2 Offset Change Their Reported Results?

**Status**: Answered

**Depends on**: EXP-023, EXP-024, v0.4.4/FALSIFICATION_REVIEW.md, INV-005, EXP-018, EXP-021

**Answer**: Yes, substantially. The bug (EXP-023/024 read the Block1 header's constant first word, always `4`, and mislabeled it as the body length `N`, causing `block1Start + b1Word0*4` to always land on Block1's own body instead of Block2) was corrected using the already-established formula `block2Start = block1Start + (N+4)*4` with `N` read from `block1Start+12`. Results: (1) `secCount=0 for ALL 1,172 faces` is corrected -- at the right offset, Block2 header is valid for 1,172/1,172 faces and `secCount` matches an independent INV-009 cross-check 1,172/1,172. (2) `0 VALID candidates in EXP-024` is corrected -- 1,172/4,688 candidates are now VALID, exactly matching EXP-023's face count and resolving the previously unacknowledged contradiction between the two experiments. INV-016/017/018 all pass 100% under the corrected pipeline. (3) The `661/1,172 alternative-header correlation` is **unchanged** -- that detection logic never used the buggy offset. A new, exceptionless correlation was found between `secCount` and alternative-header presence/N-value (see OQ-018); this is recorded as an observation only, with no semantic meaning assigned.

**Evidence archive**: `v0.4.5/CORRECTION_NOTE.md`, `v0.4.5/SUMMARY.md`, `knowledge/evidence/2026-08-13_v0.4.5-EXP023-corrected.md`, `knowledge/evidence/2026-08-13_v0.4.5-EXP024-corrected.md`

**Will eliminate or constrain**: OQ-016 (answered), OQ-018 (new).

**Evidence to archive**: Corrected scripts, corrected raw JSON results, before/after comparison tables, root-cause analysis. (Complete -- see evidence archive above.)

**Last updated**: 2026-08-13

---

## NQ-010: Is The secCount / Alternative-Header Correlation (OQ-018) Exceptionless?

**Status**: Answered

**Depends on**: NQ-009, EXP-023-CORRECTED (v0.4.5), OQ-018

**Answer**: Yes, on the tested corpus. EXP-026 (v0.4.6) independently re-derived the 1,172-face set using the v0.4.5-corrected Block1/Block2 offset formula (not the buggy v0.4.4 arithmetic) and hunted for counterexamples in four directions: secCount=1 without an N=1 alternative; secCount=2 without an N=2 alternative; secCount>=3 with any alternative; alternative N inconsistent with secCount. Result: 0 counterexamples in all four directions, across all 1,172 faces and each of the 7 files individually. The correlation is recorded as INV-019 (Status: Correlation, not a proven causal or structural law). Causal direction and semantic meaning remain explicitly unresolved. The alternative-header detection window (N∈{1,2} at fixed offsets mp-20/mp-24) was not extended, and HEADPHONE (62 faces) was not tested (not present in this repository checkout) — both noted as known gaps, not resolved by this experiment.

**Evidence archive**: `v0.4.6/SUMMARY.md`, `knowledge/evidence/2026-08-13_v0.4.6-EXP026.md`, `knowledge/KNOWN_INVARIANTS.md` INV-019.

**Will eliminate or constrain**: OQ-018 (causal-direction question narrowed, not closed).

**Evidence to archive**: Corrected extraction script, raw per-face JSON, counterexample counts by direction and by file. (Complete — see evidence archive above.)

**Last updated**: 2026-08-13

---

## NQ-008: Can Normal-Gap Loop-Splitting Failure Be Reproduced And Archived?

**Status**: Retired. The saved strips and exact B-rep now provide the loop and surface checks directly.

**Depends on**: v0.3.0-v0.3.3 diagnostic scripts and representative files.

**If answered**: Strengthens FH-005 with raw evidence and exact corpus counts.

**Will eliminate or constrain**: Attempts to revive normal-discontinuity loop splitting without new evidence.

**Evidence to archive**: Diagnostic output showing false splits on strip diagonals, input files, face ids, threshold settings.

**Last updated**: 2026-06-27

---

## NQ-013: What Is the Exact VC-Diameter Relationship for Cylindrical Surfaces?

**Status**: Answered (relationship NOT linear)

**Depends on**: EXP-027, EXP-028

**Answer**: EXP-028 FALSIFIED the linear scaling hypothesis. C04 (5mm) vc=70, C05 (3mm) vc=56. Ratio 70/56=1.25 ≠ diameter ratio 5/3=1.67. With only 2 data points, exact relationship cannot be determined. Need third diameter (e.g., 4mm) to fit power law vc = a * diameter^b.

**Will eliminate or constrain**: OQ-021 (hole geometry encoding). Linear scaling rejected.

**Evidence to archive**: `v0.4.7/EXP028_HOLE_DIAMETER.json`, `knowledge/evidence/2026-08-14_v0.4.7-EXP028.md`.

**Last updated**: 2026-08-14

---

## NQ-014: Is the DisplayList Re-Serialized on Any Face Change?

**Status**: Answered (YES, re-serialized)

**Depends on**: EXP-027, EXP-028

**Answer**: EXP-028 confirmed that binary diffs are dominated by inter-face metadata (50-80%). Face start offsets shift globally when faces are added/modified. The entire DL is re-serialized, not just affected faces.

**Will eliminate or constrain**: OQ-022 (feature locality). Incremental parsing not possible.

**Evidence to archive**: `v0.4.7/EXP028_FEATURE_LOCALIZATION.json`, `knowledge/evidence/2026-08-14_v0.4.7-EXP028.md`.

**Last updated**: 2026-08-14

---

## NQ-015: Do SLDPRT Vertices Correspond to Exact STEP/STL Vertices?

**Status**: Answered (NO, tessellated approximations)

**Depends on**: EXP-027, EXP-028

**Answer**: EXP-028 FALSIFIED exact correspondence. SLDPRT↔STEP exact matches: 3/24 (C00), 6/212 (C04), 4/60 (C03). Mean distance ~0.01mm. SLDPRT vertices are DisplayList tessellation, not exact B-rep vertices.

**Will eliminate or constrain**: OQ-023 (vertex semantics). Parser output cannot be directly compared to STEP geometry.

**Evidence to archive**: `v0.4.7/EXP028_VERTEX_CORRESPONDENCE.json`, `knowledge/evidence/2026-08-14_v0.4.7-EXP028.md`.

**Last updated**: 2026-08-14

---

## NQ-016: What Is the Chord-Error Tolerance for DisplayList Tessellation?

**Status**: Ready

**Depends on**: EXP-028

**If answered**: Determines the maximum distance from SLDPRT vertices to true B-rep surfaces.

**Will eliminate or constrain**: OQ-024 (tessellation parameters), provides validation tolerance for parser output.

**Evidence to archive**: Distance from SLDPRT vertices to STEP surfaces, chord error calculation, tolerance bounds.

**Last updated**: 2026-08-14

---

## NQ-017: Does a Third Diameter Data Point Confirm VC-Diameter Relationship?

**Status**: Answered as a measurement and retired as a model. C11's 4 mm cylinder has `vc=64`
(EXP-030); three quantized counts do not establish a universal power law, and Block1/2 are now
decoded structurally.

**Depends on**: EXP-028, new controlled model (C11 with 4mm hole)

**If answered**: Fits power law vc = a * diameter^b, distinguishes linear from non-linear relationships.

**Will eliminate or constrain**: OQ-021 (hole geometry encoding), provides exact vc prediction formula.

**Evidence to archive**: vc for 4mm hole, power law fit, R² value, residual analysis.

**Last updated**: 2026-08-14

---

## NQ-018: Do Block1 Tokens Change with Scale or Translation?

**Status**: Answered (EXP-034). They were invariant under the tested scale and translation; the
later edge-ID mapping explains why those transformations preserve them.

**Depends on**: EXP-029, C01 (20mm cube), C02 (translated cube)

**If answered**: Determines if tokens encode face orientation or tessellation parameters.

**Will eliminate or constrain**: OQ-001 (Block 1 grammar), H5 (tessellation parameters), H6 (face orientation).

**Evidence to archive**: Token comparison between C00 (10mm) and C01 (20mm), C00 and C02 (translated).

**Last updated**: 2026-08-14

---

## NQ-019: What Do the Alternating Tokens (150, 153) in Cylindrical Faces Represent?

> **Correction, 2026-09-14 (EXP-042–046):** Answered by geometric edge mapping and downstream metadata. Values 150/153 label the two cylinder boundary curves in the corresponding controlled models. Evidence: [v0.4.8 report](../v0.4.8/README.md).

**Status**: Answered by EXP-042–046. Values 150 and 153 are edge IDs for the two cylinder boundaries
in those controlled files.

**Depends on**: EXP-029

**If answered**: Determines if tokens encode tessellation angles or other parameters.

**Will eliminate or constrain**: H5 (tessellation parameters), OQ-003A (VALUE semantics).

**Evidence to archive**: Token analysis across multiple cylindrical faces, correlation with geometry.

**Last updated**: 2026-08-14

---

## NQ-020: Do Different Face Types Have Different Token Signatures?

**Status**: Retired by the Block1 edge-ID mapping. The apparent signatures describe serialized
topology, not a face-type classifier.

**Depends on**: EXP-030

**If answered**: Determines if token patterns can be used to classify face types (cube, cylindrical, fillet, etc.).

**Will eliminate or constrain**: OQ-001 (Block 1 grammar), H5 (tessellation parameters), OQ-003A (VALUE semantics).

**Evidence to archive**: Token comparison across face types (cube, cylindrical, fillet, chamfer), correlation with surface geometry.

**Last updated**: 2026-08-14

---

## NQ-021: Do Token Signatures Correlate with Face Orientation?

**Status**: Retired by the Block1 edge-ID mapping. The correlations came from stable topology and ID
allocation in the controls.

**Depends on**: EXP-031

**If answered**: Determines if token signatures can be used to predict face orientation.

**Will eliminate or constrain**: OQ-001 (Block 1 grammar), H5 (tessellation parameters), OQ-026 (face orientation).

**Evidence to archive**: Token comparison across faces with different orientations, correlation with face coordinates.

**Last updated**: 2026-08-14

---

## NQ-022: Do Token Signatures Correlate with Model Type (Fillet/Chamfer/Hole)?

**Status**: Retired by the Block1 edge-ID mapping.

**Depends on**: EXP-032

**If answered**: Determines if token signatures can be used to predict model type or feature type.

**Will eliminate or constrain**: OQ-001 (Block 1 grammar), H5 (tessellation parameters), OQ-028 (face orientation).

**Evidence to archive**: Token comparison across models with different features (fillet, chamfer, hole), correlation with model type.

**Last updated**: 2026-08-14

---

## NQ-023: What Global Model State Property Causes Signature Changes?

**Status**: Retired. No global signature state is needed once the values are read as edge IDs.

**Depends on**: EXP-033

**If answered**: Determines what property is common to fillet/chamfer models but absent in hole models that causes token signature changes.

**Will eliminate or constrain**: OQ-032 (global model state mechanism), provides predictive model for signature changes.

**Evidence to archive**: Comparison of global model state properties across C00, C03, C09, C04; identification of distinguishing property; prediction test on new models.

**Last updated**: 2026-08-14

---

## NQ-024: Why Do -X/-Y Signatures Remain Unchanged While +X/+Y Change?

**Status**: Retired. EXP-038 and the edge-ID join localize the change to faces whose boundary
topology changed.

**Depends on**: EXP-033

**If answered**: Determines the mechanism by which global model state affects some orientations but not others.

**Will eliminate or constrain**: OQ-032 (global model state mechanism), OQ-030 (C03/C09 signature differences).

**Evidence to archive**: Analysis of -X/-Y vs +X/+Y face properties, adjacency patterns, serialization order.

**Last updated**: 2026-08-14

---

## NQ-025: What Distinguishes Feature-Induced Changes from Geometric Transformations?

**Status**: Retired. Feature edits can replace or split boundary edges; scale and translation keep
the same edge references.

**Depends on**: EXP-033, EXP-034

**If answered**: Determines why fillet/chamfer features cause token signature changes on unrelated faces, while scale/translation do not. Identifies the specific property that distinguishes feature-induced changes from geometric transformations.

**Will eliminate or constrain**: OQ-032 (global model state mechanism), OQ-033 (fillet/chamfer common property), provides predictive model for token signature changes.

**Evidence to archive**: Comparison of C00/C03/C09 (feature models) vs C00/C01/C02 (transformation models); identification of distinguishing property; analysis of topological changes vs geometric changes.

**Last updated**: 2026-08-14

---

## NQ-026: Why Do Fillet/Chamfer Produce Global Token Changes While Shell and Holes Do Not?

**Status**: Retired. The claimed global effect does not survive the edge-ID mapping and later
topological checks.

**Depends on**: EXP-033, EXP-034, EXP-035

**If answered**: Determines the specific property that distinguishes fillet/chamfer from shell and holes. Identifies why fillet/chamfer cause token changes on unrelated faces while shell and holes do not.

**Will eliminate or constrain**: OQ-032 (global model state mechanism), OQ-033 (fillet/chamfer common property), OQ-035 (why feature operations cause token changes).

**Evidence to archive**: Comparison of C00/C03/C09 (fillet/chamfer) vs C00/C04/C05/C10/C11 (hole/shell); analysis of what fillet/chamfer have in common that shell/holes do not; analysis of external boundary modification hypothesis.

**Last updated**: 2026-08-14

---

## NQ-027: Why Does Adding a New Face at an Edge Cause Global Token Changes?

**Status**: Retired as phrased. EXP-038 localizes changes to the edited boundary; EXP-090 supplies
the split-line control that separates new-face adjacency from boundary modification.

**Depends on**: EXP-036

**If answered**: Determines the mechanism by which adding a new face at an edge location causes token changes on unrelated faces. Identifies what property of the added face causes the token changes.

**Will eliminate or constrain**: OQ-036 (why fillet/chamfer produce global token changes), OQ-032 (global model state mechanism), OQ-033 (fillet/chamfer common property).

**Evidence to archive**: Comparison of C03/C09 (which add a new face) vs C04/C05/C10/C11 (which do not); analysis of the added face's properties; analysis of token change patterns.

**Last updated**: 2026-08-14

**AUDIT NOTE (2026-08-14, Archivist Audit) — confound analysis before running any follow-up experiment:**

This question's premise ("adding a new face at an edge correlates with global token-signature changes") is plausible but not yet cleanly isolated from several confounds present in the current corpus. Full detail in `knowledge/evidence/2026-08-14_archivist-audit-EXP027-036.md`.

1. **"Adds a face" is not the discriminator.** EXP-036's own "added" metric (0 for holes/shell) is a measurement artifact of an orientation-bucket-collision bug in `exp036_feature_class_differential.js` — holes and shell also add faces (C04: +1 cylindrical face; C10: +5 inner walls, per EXP-035), the script just fails to detect them. So all four feature types tested (fillet, chamfer, hole, shell) add at least one face; "adding a face" per se cannot be what separates the two groups.
2. **"At an edge" has not been directly measured.** No script in EXP-027–036 computes real topological adjacency (shared edges/vertices) between the new face and existing faces. EXP-033's `isAdjacentToModified()` uses a same-orientation-label heuristic that cannot detect true adjacency on this corpus (Finding A in the audit file) — its "FALSIFIED" adjacency conclusion should be treated as untested, not as ruling adjacency out. "Adding a face at an edge" is currently a plausible domain-informed inference (fillet/chamfer are CAD edge features by definition) rather than a measured discriminator.
3. **Single edge location tested.** C03 (fillet) and C09 (chamfer) both consistently change face index 2/3 (+X/+Y) — see EXP-033 §4.3. No evidence in the archive shows the fillet and chamfer were applied to *different* edges of the cube. If both were applied to the same edge, the corpus has tested one edge-feature location with two feature types, not multiple independent locations, and cannot distinguish "faces adjacent to *the* modified edge change" from "faces at index 2/3 change whenever any edge-type feature is applied, regardless of which edge."
4. **Confounded variables not yet separated**, per the task's own list: feature type (edge feature vs. cut/hole feature) is perfectly confounded with "adds a face touching a pre-existing edge" in this corpus, because SolidWorks has no edge-modifying feature that doesn't also add a face, and no non-edge feature in the corpus that adds a face touching a pre-existing edge. Face ordering/serialization order is not ruled out either (face index happens to be identical across all compared models, so index-based and adjacency-based explanations remain indistinguishable with the current data).

**Recommendation**: NQ-027 is a reasonable next research direction in principle, but should not be pursued via a repeat of EXP-036's methodology. See NQ-028 for the smallest experiment that would discriminate "location-specific/adjacency-based" from "feature-type/global-state-based" explanations. Do not promote H8 ("adding a new face at an edge") beyond Hypothesis status until that test (or an equivalent one) is run.

**UPDATE (2026-08-15, EXP-037/EXP-038)**: Confounds (2) and (3) above are resolved. (2) "At an edge" is now directly measured via real vertex/edge-sharing adjacency (`computeAdjacency()`, EXP-037/038) rather than inferred — confirmed true for both tested edges. (3) A second edge location was tested (EXP-038, using a real C12 model supplied by the user): the changed-face set relocated to track the new edge, ruling out the "always faces 2/3 regardless of edge" alternative. Confound (1) ("adds a face" is not the discriminator — all four feature types add a face) remains valid and untouched by EXP-037/038. Confound (4) (WHY adjacency/direct-modification triggers a token change, and whether "real adjacency" vs. "this face's own vertices were directly modified" can be separated) remains open — see `knowledge/evidence/2026-08-15_v0.4.7-EXP038.md` Section 7. NQ-027's core "why" question is therefore still open, but with two of its four original confounds removed and Hypothesis H8 upgraded from Hypothesis to Strong Evidence (not Verified) for the location/adjacency-based framing specifically.

---

## NQ-028: Does Fillet/Chamfer Applied to a Different Edge Move the Affected Faces? (Smallest Discriminating Test for NQ-027)

**Status**: **Answered 2026-08-15 (EXP-038)**, for the two edge locations tested. A real C12 model (1mm fillet, edge shared by -X/-Y, verified from its own STEP file) was supplied by the user and compared against C00/C03 using EXP-037's tooling (with a validated bounding-box-center correspondence refinement). Result: the Block1 token-changed face set relocated from {+X,+Y} (C03) to {-X,-Y} (C12) — exactly the two faces bordering the new fillet edge, matching each model's own real (vertex-computed) adjacency set, and structurally unmodified in both cases. Face index also changed ({2,3}→{0,1}). **Verdict: Strong Evidence for the location/adjacency-based explanation (a) below, and Hypothesis B / (b) as literally stated is falsified** — not Verified/invariant (n=2 edges; mechanism and the adjacency-vs-direct-modification confound remain open). See `knowledge/evidence/2026-08-15_v0.4.7-EXP038.md`. No further experiment was begun after EXP-038, per instruction.

Status history: Blocked — attempted 2026-08-14 (EXP-037), core question NOT answered at that time. The controlled-corpus SLDPRT files were absent from this repository/environment entirely, and the archived JSON corpus contained exactly one fillet model (C03) and one chamfer model (C09), both confirmed (independently, by face-index tables in EXP-033 §4.3 and by EXP-037's own vertex-based adjacency computation) to modify the same physical edge. A new model was required; see `knowledge/evidence/2026-08-14_v0.4.7-EXP037.md` §6 for the exact specification (base = C00, 1mm fillet or chamfer on the edge shared by -X/-Y, suggested name `C12_cube_fillet_1mm_edge2`) — this is exactly the model the user supplied for EXP-038. EXP-037 built and validated the analysis tooling this question needed (`v0.4.7/exp037_edge_location_and_adjacency.js`: real vertex/edge-sharing adjacency, centroid-distance face correspondence); EXP-038 reused it with one measured refinement (bounding-box center) required once tested against the real C12 file.

**Depends on**: EXP-033, EXP-036, EXP-037, EXP-038, and the confound analysis in NQ-027 above.

**Answer** (EXP-038, 2026-08-15): (a) **location/adjacency-based** is supported by the evidence: for both tested edges, the specific faces that change are exactly the ones topologically adjacent (real, vertex-computed adjacency, not orientation label) to the edge actually modified, and this relocates correctly when the edge moves. (b) **feature-type/global-state-based, as literally stated** ("the same faces, index 2/3 or +X/+Y, change... independent of which edge") is falsified: C12 changes indices {0,1} / orientations {-X,-Y}, not {2,3} / {+X,+Y}. This is Strong Evidence, not a Verified invariant — n=2 edges, both vertical, both on the same cube; the mechanism is unknown; and "real topological adjacency" vs. "this face's own vertices were directly, if minutely, modified by the trim" remain confounded for edge-type features in this corpus (both point to the identical face set by construction). See `knowledge/evidence/2026-08-15_v0.4.7-EXP038.md` Section 7 for the full anti-overclaim discussion.

**Historical text below retained for continuity (proposed method, written before EXP-038 executed it):**

**If answered**: Directly discriminates two competing explanations for the EXP-033/036 "global token change" effect: (a) **location/adjacency-based** — the specific faces that change are always the ones topologically adjacent to whichever edge was actually modified; vs. (b) **feature-type/global-state-based** — the same faces (index 2/3, +X/+Y) change whenever *any* edge-type feature (fillet/chamfer) is applied anywhere on the model, independent of which edge. The current corpus cannot distinguish these because only one edge (the one between +X and +Y) has ever been filleted/chamfered.

**Proposed method** (generation not executed by EXP-037 — analysis tooling built and validated there, 2026-08-14; model supplied by the user and executed as EXP-038, 2026-08-15): Generate one additional controlled model — the same C00 base cube with a 1mm fillet (or chamfer) applied to a *different* edge, e.g. the edge shared by -X and -Y (or by +X and -Y), rather than the +X/+Y edge used by C03/C09. Parse it with the validated pipeline (or, for consistency with EXP-037, extract full per-face vertex arrays the way `vertex_analysis.js` does), and run `v0.4.7/exp037_edge_location_and_adjacency.js`'s `analyzePair`/`computeAdjacency`/`matchFaces` against a new `C00_cube_10mm_vs_C12_...` pair to check which faces' Block1 token signatures change relative to C00, and whether the real (vertex-computed) adjacency set moves with the new edge.
- If the changed faces are now -X/-Y (i.e., track the new edge location) → supports the location/adjacency-based explanation. **This is what happened** — see Answer above.
- If the changed faces are still +X/+Y (i.e., independent of which edge was modified) → falsifies the adjacency-based explanation and supports a feature-type or global-serialization-counter explanation instead (e.g., "the first edge-type feature in the tree always perturbs faces 2/3" or a monotonically-incrementing internal ID unrelated to geometric location).

Either outcome is a clean falsification of one branch, making this the highest information-gain single experiment available for NQ-027. It requires generating exactly one new SLDPRT file (not currently in the archived corpus) — no new tooling.

**Will eliminate or constrain**: NQ-027, OQ-032, OQ-033, OQ-036. (See those entries for updates reflecting EXP-038's answer.)

**Evidence to archive**: New model's Block1 token signatures by orientation, side-by-side with C00/C03/C09; explicit statement of which edge was modified; face index/orientation table matching EXP-033 §4.3's format. **Archived**: `knowledge/evidence/2026-08-15_v0.4.7-EXP038.md`, `v0.4.7/EXP038_RESULTS.json`, `v0.4.7/EXP038_SUMMARY.md`.

**Last updated**: 2026-08-15 (answered by EXP-038; originally added 2026-08-14 by Archivist Audit)

---

## NQ-029: Is Adjacency-Without-Modification Ever Sufficient, and Can a Model Fully Isolate It From Direct Modification?

> **Correction, 2026-09-14 (EXP-042–046):** C13 is no longer a prerequisite for parsing B1/B2. Its causal/persistent-ID question is distinct from the now-established format mapping; keep it as optional future input. Evidence: [v0.4.8 report](../v0.4.8/README.md).

**Status**: Answered for the proposed split-line control (EXP-090).

**Answer, 2026-11-05:** C18 is the split-line model this entry said was missing. Its line crosses
the top face at `y=0.005`. In both SW2011 and SW2022, the `y=0` side keeps the same four vertices,
four native edge IDs and raw Block1 bytes even though its top neighbor changes from the original
top face to the newly created lower top face. The two `x` sides gain a midpoint and edge ID where
the split reaches their boundary, and both Block1 arrays grow from six to eight words. Adjacency to
a newly created face is therefore not sufficient to change Block1 in this control; changing the
face's own boundary is sufficient here. A blind check reproduced the raw sequences and native
neighbor replacement. This is one construction in two saved eras, not a universal causal law.

Evidence: [EXP-090](evidence/2026-11-05_v0.5-EXP090.md).

**Depends on**: EXP-037, EXP-038, EXP-039

**Answer (partial, EXP-039, 2026-08-16)**: Using shell (C10) and hole (C04) as controls where real adjacency and direct vertex modification come apart (unlike fillet/chamfer/C12, where they always co-occur), adjacency to changed/added geometry WITHOUT the face's own vertices moving never causes a token change: 0/12 across fillet, chamfer, hole, and shell, extending EXP-037's single qualitative shell observation to a quantified, multi-feature-type result. This makes direct modification the parsimonious explanation for every case tested (11/11 modified faces changed token, 0 counterexamples).

**What remains unanswered**: the complementary cell — direct modification WITHOUT any adjacency to new/changed geometry — has zero examples in this corpus, and EXP-039 argues (topologically) that no feature which creates a new face by editing an existing face's boundary loop can produce one: gaining a shared boundary with a new face is itself a boundary change for the neighbor, so "adjacent to new face" and "directly modified" are coextensive for that class of feature by construction. Testing modification-in-total-isolation from adjacency would need a fundamentally different mechanism.

**Proposed model** (`C14`, design-stage only, NOT built, NOT verified against real SolidWorks behavior): same `C00_cube_10mm` base, with a Split Line (or equivalent projected-curve/sketch-split feature) bisecting the +Z face into two coplanar rectangular halves (e.g. a line at `x=0.005`, spanning `y=0` to `y=0.01`, projected onto +Z). Predicted (unverified) effect: adds one new internal edge and two new vertices to +Z, splitting it into two new faces, without moving any of +Z's four original corner vertices and without touching any of the four side walls' own vertices at all. If the four side walls remain token-unchanged despite each now bordering one of the two new half-faces instead of the single original +Z face, that extends EXP-039's finding to a case with zero vertex perturbation anywhere near the new boundary. If their tokens DO change, that is the first case where pure new-face adjacency (with provably zero modification) causes a change, overturning EXP-039's interpretation. See `knowledge/RESEARCH_HANDOFF.md` "Possible Future Directions" for the same spec.

**Will eliminate or constrain**: OQ-032, OQ-033, OQ-036, Current Unknown #5 in `RESEARCH_HANDOFF.md`.

**Evidence to archive**: C14's Block1 tokens for the four side walls, before/after comparison against C00, real vertex-coordinate identity check for the side walls (expect: 100% identical), real adjacency check between each side wall and the two new split-half faces (expect: newly adjacent, 0 shared vertices with old +Z beyond the unchanged corners).

**Last updated**: 2026-08-16

**CORRECTION NOTE (2026-08-17, audit of EXP-037→EXP-040)**: The "0/12 ... 11/11" answer above needs two corrections. (1) "11/11" is wrong — `EXP039_DIRECT_MODIFICATION_NECESSITY.json` never computed it (its `rows` array excludes every directly-modified face by construction); recomputed directly from `EXP037_RESULTS.json`/`EXP038_RESULTS.json`, the real figure is **14/14 known cases (1 unknown)**. (2) More importantly for this question specifically: re-checking which faces make up the 12 "adjacent" cases against `EXP037_RESULTS.json`'s own `added[].adjacentToModelFaces` data shows every one of them is adjacent only to an already-*directly-modified* neighbor (hole's -X/-Y/+X/+Y are adjacent to the hole's own modified +Z/-Z, not to the new cylindrical face; shell's four "adjacent" faces are adjacent to the shell's own modified opening, not to any of the five new inner walls; fillet/chamfer's -X/-Y are adjacent to +Y/+Z/-Z, not to the new face). **None of the 12 cases actually test "adjacent to newly-created geometry without modification" — they test "adjacent to a directly-modified neighbor without modification," which is a different, weaker claim.** This means NQ-029's title question ("Is Adjacency-Without-Modification Ever Sufficient?") is not actually answered even partially by the existing corpus — the confound this question was meant to test around is universal across all four feature types tested here, not specific to edge-type features as EXP-038 originally scoped it. The `C14` proposal below is unaffected by this correction and remains the way to actually test the question — if anything, this correction strengthens the case for it, since no existing model in this corpus can substitute. Full derivation: `v0.4.7/EXP039_SUMMARY.md`'s matching correction note. No new experiment was run to produce this note.

**UPDATE (2026-09-13, EXP-041)**: The controlled-corpus SLDPRT files for C00–C11 were committed (`d0c6c54`), so this question can now be attacked with real binaries instead of archived JSON for the first time. It was, and **the answer is unchanged: still unanswered, and now demonstrably unanswerable within this corpus.** EXP-041 recomputed the full cross-tabulation from source across all 13 models, 12 pairs and 65 matched face correspondences — including C06, C07, C08 and C11, which no prior experiment had analyzed for tokens or adjacency at all. The discriminating cell {vertices unchanged} × {adjacent to a newly created face} contains **0 rows**. The 2026-08-17 correction above established this over five feature models; it now holds over the complete corpus. **The five newly supplied models do not break the confound and cannot** — no feature in this corpus's vocabulary creates a new face without perturbing its neighbour's own vertices. The `C13` split-line model specified in `v0.4.7/RESEARCH_DESIGN_next_experiment.md` §6 (called `C14` in the proposal below) remains **required and unbuilt**; it is now the single highest-value missing input in the project, and the case for it is strictly stronger than before, since the corpus expansion that might have substituted for it has been tried and did not. See `knowledge/evidence/2026-09-13_v0.4.7-EXP041.md` §5 and `v0.4.7/EXP041_SUMMARY.md` §5.

---

## NQ-030: Controlled models covering surface tags beyond plane and cylinder

**Status**: Answered by the later C13–C21 controls and native join (EXP-055, EXP-074, EXP-075,
EXP-078). Tags 4003–4009 are identified and evaluated for every type present in the corpus. The
historical request below predates those files.

> **Correction, 2026-11-06 (EXP-097):** not all of them. 4001–4007 and 4009 are identified. 4008 (offset, one face in `2f121983`) and 4010 (spun, 290 faces in `a4ecc6f5` and `8cd79ff5`) were found by a face-ID join in EXP-097 and haven't been evaluated. Three other values (16368, 4980815, 65536) are probably misread metadata.


**Why**: The controlled corpus C00–C12 exercises only **tag-4001 (plane)** and **tag-4002 (cylinder)** — cubes, through-holes, fillets, chamfers and a shell produce nothing else (per-model tags verified from `EXP045_RESULTS.json`, 2026-09-15). Every other surface tag is validated only against complex production models with no analytic ground truth and no controlled single-variable structure:

| tag | occurrences | models containing it |
|---|---|---|
| 4003 | 47 | distributor (17), Pocket Wheel (20), USB hub BOTTOM (8), Helical Bevel Gear (2) |
| 4005 | 35 | Pocket Wheel (26), USB hub TOP (7), distributor (1), Helical Bevel Gear (1) |
| 4006 | 42 | Helical Bevel Gear (32), Dekor (8), USB hub TOP (2) |
| 4007 | 33 | Pocket Wheel (32), USB hub TOP (1) |
| 4009 | 311 | Dekor (311) |

Consequences already visible: EXP-047/048 had to validate cone metadata against production models; EXP-050 resolved their open thread but only for tag-4003; and tags 4005/4006/4007/4009 have **no external validation at all** — only `4001` and `4002` have been checked against independently exported STEP geometry (EXP-045, 94/94 controlled faces).

**What would close it** — controlled models in the C-series style (one primitive each, built in SolidWorks 2022, exported as `model.SLDPRT` + `model.step` + `model.STL`, volume-verified at build time):

- **C13_cone** — a simple revolved or lofted cone of known half-angle and base radius (exercises tag-4003 with analytic ground truth, which no current controlled model provides).
- **C14_torus** — a revolved circular profile (a likely candidate for one of 4005/4006).
- **C15_sphere** — a revolved semicircle.
- **C16_spline_surface** — a lofted or swept surface over a known spline (a likely candidate for 4009, which currently occurs *only* in Dekor).
- **C17_cube_splitline** — the Split Line model specified in `v0.4.7/RESEARCH_DESIGN_next_experiment.md` §6, still unbuilt and still the only construction that populates the empty adjacency/modification cell (see NQ-029).

Each should be a single feature on a known base so the surface parameters are analytically predictable, matching how C00–C12 were built.

**Blocking**: no SolidWorks access exists from this environment; these must be supplied the same way C12 and C00–C11 were.

**Date raised**: 2026-09-15 (EXP-050).

---

## NQ-031: Can curved faces be exported as analytic STEP surfaces rather than facets?

**Status**: Answered (EXP-076 and EXP-078). Exact STEP now writes the native analytic and NURBS
surfaces with their B-rep trim curves; every real part with a solid export was covered in EXP-078.

**Raised by**: EXP-053 (`converter/v0.1`).

`converter/v0.1` emits analytic `PLANE` surfaces for tag-4001 faces and facets everything else.
The blocker is *not* the surface definitions — cylinders and cones carry axis point, direction
and radius, validated against independently exported STEP in EXP-045 (94/94 controlled faces)
and EXP-048 (8/8 USB hub cone records). C04's cylinder, for instance, gives axis base
`(0.005, 0.005, 0)`, direction `(0,0,1)`, radius `0.0025` — a complete `CYLINDRICAL_SURFACE`.

The blocker is the **trim curves**. A cylindrical face's boundary is a circle, but the stored
boundary cycle is a polygon (34 segments on C04's hole). Emitting `CYLINDRICAL_SURFACE` trimmed
by a 34-gon would be worse than faceting: it claims an exact surface while bounding it with an
inexact curve.

**Measured immediately, 2026-09-20, and the answer is "not yet".** Radial residual of tag-4002
boundary-cycle vertices against the stored radius:

| corpus | 4002 faces | vertices | worst residual | worse than 1e-5 mm |
|---|---|---|---|---|
| controlled C00–C12 | 10 | 538 | **6.05e-7 mm** | 0 |
| full corpus (24 files) | 276 | 9,669 | **1.20e-1 mm** | **1,518** |

On the controlled corpus the boundary vertices *are* on the cylinder — worst residual 6e-7 mm,
at float32 noise for these dimensions (~1.2e-7 mm at a 2.5 mm radius), mean below 4e-7 mm on
every face. Taken alone that would say circles are directly fittable and analytic export is
straightforward.

It does not generalise. Across the full corpus 1,518 of 9,669 boundary vertices lie more than
1e-5 mm off the stored radius, the worst by 0.12 mm in Pocket Wheel — five orders of magnitude
beyond float32 noise. Those vertices are not on the cylinder at all. This is the EXP-050
situation generalised: some boundary-cycle vertices are interpolated or chord points rather than
surface samples, and the controlled corpus's simple full-circle through-holes happen to avoid
the case entirely.

**So the caution was right and the controlled corpus is not sufficient to settle this.** Building
`CYLINDRICAL_SURFACE` export on the controlled-corpus result would produce exact output for
cubes with holes and silently wrong trim curves on real parts.

**What would settle it**: characterise *which* boundary vertices deviate. Candidate
explanations to separate — (a) the cycle includes vertices belonging to an adjoining face rather
than the cylinder, (b) the face is a partial or trimmed cylinder whose boundary is not a circle,
(c) the stored radius applies to a different portion of a compound face. The per-vertex data
needed is already in `parser/v0.2` output; no new models are required. Worth also checking
whether the deviating vertices correlate with the `edgeIds` on the cycle, since a cycle mixing
two edge IDs is a hint for (a).

**Not blocked on new models** — the existing corpus has 276 tag-4002 faces with parameters.

**Date raised**: 2026-09-20 (EXP-053). **Measured same day**; left open.

---

## NQ-034 — Does the DisplayLists record layout vary across `_DL_VERSION_*`?

The modern container declares a DisplayLists format version in a stream we have never read.
Across the 21-file modern corpus: `_DL_VERSION_13000` (2 files), `14000` (1), `15000` (15),
`16000` (1), `17000` (2).

Our parser treats the format as monolithic and has been validated across all five versions
without ever consulting the declaration. That our invariants hold across five declared versions
strengthens them. But being right by accident is not the same as being right on purpose: if a
future version changes the record layout, we will misparse it silently rather than reject it.

**What would settle it**: read the tag, group corpus results by it, and check whether any
per-face invariant (array order, `Block2[i] = 2L[i] − 2`, Block3 count) correlates with version.
If nothing correlates, the tag is advisory and the parser should still surface it and warn on
unseen values.

**Not blocked** — the data is already in the corpus.

**Date raised**: 2026-09-20.

## NQ-035 — Can a face record legitimately carry zero normals?

XRTC5/sldprt-export's code explicitly permits a face record with zero normals entries. Our
parser requires `normals.count === positions.count` and would reject such a record outright.

Tested against our corpus: 21 files, 1,272 faces accepted, **0 records rejected**. The case does
not occur here.

**This does not refute their claim.** Our corpus is 21 curated files and absence in it is weak
evidence about the wild. The asymmetry matters: if the case is real, we reject a valid face and
lose geometry silently from the user's point of view.

**What would settle it**: a part that exhibits it. Failing that, decide the policy deliberately —
either keep rejecting and say so in the error, or accept and synthesise normals from strip
winding, flagged in output.

**Blocked on** a model exhibiting the case, or on reading sldprt-export's source closely enough
to learn what produces it.

**Date raised**: 2026-09-20.

## NQ-036 — Does the "extended" tessellation-table header (cadmpeg AL-03) occur here?

cadmpeg's open-items document describes an extended per-face tessellation-table header form
carrying a nonzero token in a slot we have only ever observed at a fixed value. Our parser
throws `Unsupported strip control` on anything but `1`.

**What would settle it**: scan the corpus for face records whose control token is not 1, and for
signature matches our `findAll` currently walks past. If none occur, record the negative result
with the corpus size so the claim is bounded rather than ignored.

**Not blocked**.

**Date raised**: 2026-09-20.

## NQ-037 — Enumerate node types in the inflated `Config-0-Partition`

**Status**: Answered by EXP-071 onward. The typed reader enumerates and resolves the native entity
graph; EXP-075 validates the controlled bodies against SolidWorks STEP.

[CONTAINER_AND_STREAMS.md](CONTAINER_AND_STREAMS.md) §5 establishes that the partition inflates
to a Parasolid XT transmit file in 21/21
modern files, schema base `13006` in every case. Nothing has been decoded.

The right first milestone is deliberately small and does not require a schema table: confirm the
header, length-delimit the node stream, and enumerate node types and counts **without resolving
fields**. That alone tells us whether the body is the full B-rep or a reduced partition, and
gives a falsifiable target before any field-level work begins.

**The schema problem is not solved by this.** Per [PRIOR_ART.md](PRIOR_ART.md) §3, machine-usable Parasolid schema
data in the public ecosystem is either sourced from a Siemens SDK, of undocumented provenance,
or derived from a decompiled kernel. None of those is a clean dependency for this project. The
plane/cylinder/cone entities we care about are simple fixed structs, so deriving a minimal
schema for them independently is plausible — but that is the hard part, and it should not be
started by copying someone else's asset.

**Not blocked** for the enumeration milestone.

**Date raised**: 2026-09-20.


---

## NQ-030 status update, 2026-09-29 (EXP-074) — 4007/4009 IDENTIFIED BY NATIVE JOIN

The "no analysis can substitute" premise below no longer holds: the native B-rep is now decoded and the display
`rawId` is the native `FACE.node_id` (1272/1272 original faces). Through that join **4007 = BLENDED_EDGE** (33/33:
Pocket Wheel 32, USB TOP 1) and **4009 = SWEPT_SURF** (311/311: Dekor). Each tag maps to exactly one native type.
Remaining: a controlled model per tag to confirm against SolidWorks-reported ground truth before INV-025's table
changes, and geometric evaluation of BLENDED_EDGE/SWEPT_SURF/B_SURFACE (EXP-074 counts them, does not evaluate).
See [EXP-074](evidence/2026-09-29_v0.4.9-EXP074.md).

## NQ-030 status update, 2026-09-21 (EXP-055) — PARTIALLY RESOLVED

Four of the unknown tags are identified against SolidWorks-reported ground truth and recorded
as INV-025: **4003 cone** (previously asserted but never confirmed), **4004 sphere**,
**4005 torus**, **4006 B-surface/parametric**.

**Still open: 4007 and 4009.** Neither occurs anywhere in either corpus, so no amount of
analysis on the current files will settle them — this needs new models. Surface types not yet
exercised: surface of revolution with a non-circular profile, sweep along a spline, offset
surface, ruled surface, and blends other than a simple fillet torus. A model per candidate,
built the same way as C13–C16, would close it.

Also settled in passing: the tag encodes the **surface type, not the trimmed patch**. A 90°
torus (`C17_torus_quarter`) carries the same 4005 as a full one.

## NQ-038 — Legacy OLE2 support, now testable

**Status**: Answered by EXP-066 and the later unified readers. The historical proposal below is
retained for context.

All 25 SolidWorks 2011 models in `test files new/SW2011` are rejected with `Legacy OLE2 is not
supported`. That is expected behaviour, not a regression.

What changed is that the target is no longer blind. We now hold a controlled legacy corpus with
known geometry, known volumes and known per-face surface types, including curved primitives
(`C25_cone_sw2011_native`) and a cylindrical hole (`C26_cube_hole_sw2011_native`). Any legacy
decode can be checked against known answers instead of inferred ones.

Open sub-questions: does legacy DisplayLists use the same per-face record grammar? Does it carry
the same surface tag values (INV-025), or a different numbering? Is Block1's edge-ID annotation
present? `C22`/`C25`/`C26` are matched by geometry to `C00`/`C13`/`C04`, so each question can be
asked as a direct comparison.

**Not blocked** — the corpus exists.

**Date raised**: 2026-09-21 (EXP-055).

## NQ-039 — Metadata gate discards valid tags on upgraded files

**Status 2026-09-29 (EXP-074):** C23's surviving Block1 edge IDs equal the native loop→fin→edge `node_id` sets — the empty metadata table loses no edge identity. **Status 2026-09-26: fixed in `parser/v0.2` and `parser/v0.3`.** The empty-table case now retains the tag with a correspondence warning; a populated disagreement still rejects the metadata. Six upgraded-cube faces and a mutated non-empty control are covered by [the parser follow-up](evidence/2026-09-26_parser-metadata-crc.md). The original diagnosis below is retained as history.

`parser/v0.2` gates the entire forward metadata record on INV-023's edge-ID correspondence.
In `C23_cube_sw2011_to_2022` — a 2011 part opened in 2022 and resaved — the metadata edge table
is empty (`count = 0`) while Block1 still carries its edge IDs. The check fails and the parser
discards the whole record, including a surface tag that is present and correct (4001).

The fix is to separate the two cases: an **empty** edge table should be recorded as such with a
warning, leaving `typeTag` readable; a **non-empty** table that disagrees with Block1 should keep
failing loudly, since that is the corruption INV-023 actually guards against.

Not yet applied, because it changes what a populated `metadata` field means and the invariant
validation runs should be re-run against the change rather than after it.

**Date raised**: 2026-09-21 (EXP-055).


---

## NQ-034 — RESOLVED 2026-09-21 (EXP-057)

One per-face record grammar parses all five declared format versions with zero rejections:
13000 (2 files, 107 faces), 14000 (1, 375), 15000 (39, 355), 16000 (1, 400), 17000 (2, 177) —
1,414 faces total. The declared version does not select a record layout across this range.

The parser should still surface the tag and warn on a value outside 13000–17000: the evidence
bounds the range tested, it does not establish that no version ever differs.

## NQ-036 — RESOLVED as a bounded negative, 2026-09-21 (EXP-057)

Every one of 11,515 strips across 45 files carries strip control token `1`. No extended
tessellation-table header form occurs anywhere in the corpus, which spans five declared format
versions, a curated corpus and a purpose-built one.

This bounds rather than refutes the possibility. Our parser's `Unsupported strip control` error
is reachable only by a file unlike anything we hold — which is the right behaviour, so no change
is warranted.

## NQ-035 — still open, now bounded (EXP-057)

Zero of 1,414 faces carry zero normals, and zero have a normals/positions count mismatch. The
case does not occur in 45 files. Still open because absence in our corpus is weak evidence about
the wild, but the parser's strict check costs nothing on anything we have seen.

## NQ-040 — Verify container CRC-32 in the parser

**Status 2026-09-26: applied to the modern container reader.** Successfully inflated, plausibly named streams have their stored CRC-32 verified; a DisplayLists CRC mutation fails and the existing corpus passes. The scan's false-hit and candidate-selection limits remain explicit in [the parser follow-up](evidence/2026-09-26_parser-metadata-crc.md). The original proposal below is retained as history.

EXP-057 established that the `u32` at stream-header + 14 is a CRC-32 of the inflated stream
bytes: 1,730 named streams verified, 0 mismatches, 0 undecompressible.

`parser/v0.1`'s container reader currently uses that field only as a heuristic filter
(`>= 65536`) and never checks it. Container extraction has been flagged as unvalidated since it
was inherited unchanged; this is the check that would validate it.

Proposed: verify the CRC after inflating and report a stream that fails as corrupt or misframed
rather than parsing it. Deliberately not applied yet — it changes which inputs the parser
accepts, and the invariant runs should be re-run against the change rather than after it.

Note on the scan: a 6-byte signature swept across a whole file produces false positives. In this
corpus 1,465 spurious hits failed to decompress and 10 mismatched, all with non-printable names,
none with a printable one. Any implementation must separate those or it will report phantom CRC
failures.

**Date raised**: 2026-09-21 (EXP-057).


---

## NQ-041 — `textPrefix()` is schema-locked

**Status 2026-09-26: independently addressed for the initial BODY declaration prefix by EXP-069.** A length-driven text reader agrees with the binary declaration reader on all 49 export pairs (two distinct era-specific prefixes). The historical EXP-058 script itself is unchanged, and later declaration types are not covered. See [EXP-069](evidence/2026-09-26_v0.4.9-EXP069.md).

`v0.4.9/exp058_schema_boundary.js`'s text reader asserts a hardcoded preamble
`/^230 0 \d+ \d+ /`. SolidWorks 2011 writes `186 0 12 27`.

```
SW2011 exports:  binary() parsed 25, failed 0
                 textPrefix() parsed 0, failed 25   ("unknown text preamble")
```

This matters more than a parsing inconvenience: the text reader is the *cross-validation half*
of the method. Without it the binary read has nothing independent to check against, so the
reader generalizes to other schemas precisely where its verification does not.

Fix: read the preamble by its declared structure rather than matching a literal, the same
mistake-and-correction as the greedy name regex in EXP-056.

**Date raised**: 2026-09-21 (EXP-059 §5).

## NQ-042 — The declaration trailing bytes cannot be decoded from any corpus we hold

Every schema entry has `00 01` after `code`; every corresponding text value is `0`. Two readings
fit equally well — `u16be` (disagreeing with the text) or `u8` flag + a separate always-1 byte
(agreeing) — and nothing in 312 export entries, 192 partition entries or the SW2011 set can
separate them, because every candidate is constant.

`parasolid/v0.1/src/xt-reader.js` now exposes the raw bytes and refuses to name the field.

**What would settle it**: any file whose text flag is nonzero, or whose trailing bytes are not
`00 01`. None exists in our corpora. This is genuinely blocked on new material, not on analysis.

**Date raised**: 2026-09-21 (EXP-059 §3).

## NQ-043 — The value at `Z + 5` may be a node count

At the declaration boundary, `u16be` at `Z + 5` varies with model complexity while everything
before it is byte-identical:

| model | value | faces |
|---|---|---|
| `C14_sphere` | 68 | 1 |
| `C00_cube_10mm` | 232 | 6 |
| `C20_cylinders_crossed` | 297 | 8 |
| `C16_loft_spline` | 361 | 6 (four B-surfaces) |

If it is a node count it is the natural next milestone for NQ-037, and it is checkable: a cube's
total is predictable from 6 faces, 12 edges and 8 vertices plus their surfaces and curves.

**Not blocked.**

**Date raised**: 2026-09-21 (EXP-059 §7).


---

## NQ-043 — ANSWERED 2026-09-22 (EXP-067): it is `BODY.highest_node_id`

**Update 2026-09-29 UTC:** Actual entity IDs are now enumerated by [EXP-071](evidence/2026-09-29_v0.4.9-EXP071.md). Equality with the largest surviving decoded ID holds in 94/98 controlled exports and fails with gap 16 in both eras' lofts, in both formats. Every positive decoded ID is unique and at or below the ceiling. Only BODY ceiling and ATTRIBUTE node-ID fields differ as non-floating values between paired formats; no FACE node ID differs. Allocation-history semantics remain unproven. [EXP-072](evidence/2026-09-29_v0.4.9-EXP072.md) records native/export graph comparisons and the loft's geometry differences.

The published XT spec gives `struct BODY_s` as `int highest_node_id` followed by six pointer
fields, then `double res_size` ("size box", normally 1000) and `double res_linear` (linear
precision, normally 1.0e-8). Since `Z` terminates a schema-delta edit script rather than a record,
the tokens after it are the rest of the BODY node: `<index> <highest_node_id> <pointers> 1e3 1e-8`.

Verified on our own corpus, three independent positional predictions:

| check | SW2022 | SW2011 |
|---|---|---|
| `index == 1` (spec: index 1 is the root node) | **24/24** | **25/25** |
| `res_size == 1000` present | **24/24** | **25/25** |
| `res_linear == 1e-8` immediately after | **24/24** | **25/25** |
| fields between candidate and `res_size` | 9, constant | **6**, constant |

SW2011's gap of **6 matches the 2006 spec's struct exactly**, as does its worked example
(`12 1 12 0 2 0 0 0 0 1e3 1e-8`). SW2022 has three more pointer fields — which is what the
`C/D/I/A` edit script exists to encode.

The positional identification is compatible with prior correlations involving topology and
feature history, but does not establish whether the stored ceiling includes deleted entities.
EXP-070 additionally checks the first six/nine pointer slots and two precision doubles against
paired binary exports, 49/49, with only one repeated pointer pattern. See
[EXP-070](evidence/2026-09-26_v0.4.9-EXP070.md).

Still open: whether the value equals the maximum `node_id` over the body's nodes. That needs
entity records enumerated, and `node_id` is the first field of each entity struct. See
[EXP-067](evidence/2026-09-22_v0.5-EXP067.md).

## NQ-043 — ANSWERED in part, 2026-09-21 (EXP-060)

The field is real: only two byte positions vary in the 40 bytes after `Z`, and the surrounding
constants include the transmit's size box (1000.0) and resolution (1e-8), so it is a genuine
record boundary. The field is `u32be` at `Z+3`.

**It is not a node or topology count.** `C04_cube_hole_5mm` and `C06_cube_hole_moved` have
identical topology and differ only in the hole's position; the field reads 316 and 293.

> **WITHDRAWN 2026-09-21 (EXP-064).** That comparison was the wrong one. `C05` (3 mm hole),
> `C06` (5 mm hole moved) and `C11` (4 mm hole) **all read 293** while differing from each other
> in both hole size and position; `C04` is a lone outlier at 316 with identical build-log volume
> to C06. In the **legacy** corpus the field is constant within *every* equal-topology group
> (cube 251, +1 hole 297, +2 holes 357, fillet 319) — invariant to dimension and position alike,
> which is how a topology-determined count must behave. Modern: constant in 3 of 4 groups.
> The field is topology-determined in 22/22 legacy and 21/22 modern models with one unexplained
> modern outlier, so **the node-count reading is live again**. See
> [EXP-064 §6](evidence/2026-09-21_v0.4.9-EXP064.md).

> **Refined 2026-09-21 (EXP-065).** The "unexplained modern outlier" is explained: C04 has a
> different feature tree (`Cut-Extrude1`) from C05/C06/C11 (`Cut-Extrude2`, i.e. carrying a
> deleted feature). Z tracks **topology and feature history together** — identical topology with
> identical history gives identical Z (SW2011 4/4), identical topology with different history
> does not. A plain node count is therefore still not established, and the ID-ceiling variant is
> falsified (C15: 57 > 44, C16: 369 > 355). Eleven structural candidates match 0/24 and 0/25.
> **This now needs the Parasolid node record grammar, not another correlation.**

What it does have is an exact relationship to the text form of the same body:
`binary − text == SolidWorks face count` in **24 of 24** models, over face counts 1 to 11.

Still open: what it counts. A node count remains plausible — every integer 1..176 appears in
C00's text stream — but that is a pattern, not a decode.

## NQ-038 — ANSWERED 2026-09-22 (parser v0.3, verified by EXP-066)

Legacy OLE2 **tessellation** is now decoded. `parser/v0.3` reads `DisplayLists__ZLB` out of the
SolidWorks 2011 compound file: 25/25 files, **145 faces**, matching the build-log native face
counts in every model, with no rejected records.

Independently verified in [EXP-066](evidence/2026-09-22_v0.5-EXP066.md), against ground truth
rather than against the parser that produced it:

| check | result |
|---|---|
| legacy mesh box == dimensions declared in the build spec | **7/7** |
| legacy mesh box == modern mesh box, geometry-matched models | **22/22** |
| per-face mesh inside its own stored INV-026 bounds | **145/145** |

Worst excursion 1.341e-9 m, the same float32 figure EXP-061 and EXP-064 report. The 145 also
matches EXP-064's independent count of legacy bounding records exactly — different method,
different code path, same number.

Both halves of the legacy container are therefore readable: the Parasolid partition (below) and
the tessellation. Remaining legacy gap: `SW2000-s01` and `chainwheel` carry no named DisplayLists
stream, and `plate4` uses an array layout the parser does not accept.

## NQ-038 — materially narrowed, 2026-09-21 (EXP-060)

"Legacy OLE2 unsupported" is a statement about the **DisplayLists path only**. The Parasolid
partition in the 25 SolidWorks 2011 files parses with the existing readers, unchanged:

```
16-byte section magic at offset 4   25/25
inner zlib inflated                 25/25
PS transmit header parsed           25/25
declaration prefix parsed           25/25
schema SCH_2201236_20000_13006      25/25   (base 13006, same as modern)
```

The container changed completely between 2011 and 2022; the Parasolid layer did not. B-rep
geometry in legacy files is reachable today and does **not** require legacy tessellation work
first. That reorders the remaining v0.4.9 targets: decoding the node stream now serves both
corpora at once.

Legacy specifics confirmed: the geometry stream is `DisplayLists__ZLB` (25/25) and the declared
version is `_DL_VERSION_4700`.

## NQ-044 — What is the 132-byte per-face record between Block3 and the metadata?

**Status 2026-11-23 (EXP-110)**: The tail (+92 to +131) is mostly decoded. +92 marks planes, +128
is constant 1, and when +104 and +108 are both 1 the four floats at +112 are a normal cone (a
unit vector along the outward normals and a cone cosine). Still open: the cosine's exact value,
which isn't reproduced from the stored normals; which files store cones; and +96. Blind-checked
2026-11-23: +92 holds; +128 is 0 in SolidWorks 2025/2026 saves (another layout, NQ-071); the cone is
never wider than the normals but usually narrower; +100's low 16 bits group faces by the feature
that made them, which isn't confirmed against feature ids.

`parser/v0.2` skips it as an opaque prefix. EXP-060 shows it is **not** a fourth
`[stride,8,2,N]` block: it is a per-face numeric record whose bulk decodes as `f64` in metres.
On `C00_cube_10mm` every value is 0, 0.005 or 0.010 — exactly the cube's extents and
half-extents.

Open: the exact field layout. A centre point plus extents is the obvious reading but the window
alignment is not pinned down, and the first five words are small integers that match no known
count (`0 0 1 0 0` where vertex/strip/Block1 counts are 4, 1 and 6).

Worth doing because a per-face bounding box would be directly checkable against parsed vertices
on the whole corpus, and would be the first geometry we read outside the position array.

**Not blocked.**

**Date raised**: 2026-09-21 (EXP-060 §3).


---

## NQ-044 — RESOLVED 2026-09-21 (EXP-061)

> **EXP-062 qualification, 2026-09-21:** The bounding layout is independently corroborated on 1,414 modern faces; exact analytic tightness/provenance remains open. The genuine unknown byte ranges are 0–11 and 92–131; the other alleged unknown words below overlap decoded doubles. NQ-045 remains open. Legacy partition wrapper/header compatibility does not establish identical decoded Parasolid content across versions. See [independent audit](evidence/2026-09-21_v0.4.9-EXP062.md).

The 132-byte per-face record is a bounding box plus bounding sphere in metres: centre at
`+12/+20/+28`, max at `+36/+44/+52`, min at `+60/+68/+76`, radius at `+84`. Self-consistent
142/142 on both the midpoint and the corner-radius relations. Recorded as INV-026.

The bounds are **analytic**, not tessellated — they contain the mesh bbox on 140/142 and equal it
on 0/142, the two exceptions being float32 vertex rounding at 1.3 nm.

**Still open in that record**: bytes `+0…+11`, `+32`, `+56`, `+80` and `+88…+131`. The leading
three words are small integers (`0 0 1` on the cube's face 0) matching no count we know — the
vertex, strip, Block1 and Block3 counts there are 4, 1, 6 and 6. Tail words include `4294967295`,
a plausible sentinel. Worth a pass now that the geometry half of the record is anchored.

**Update, 2026-11-05 (EXP-092):** On 13,589 modern faces whose following metadata parses, the
leading words are fixed at `[0,0,1]`. The apparent variation in the earlier arithmetic scan came
from records not owned by parsed faces. The tail has eight observed binary-word combinations. When
`u32(+104)=1` and `u32(+108)=1`, bytes `+112…+127` are four floats whose last three form a unit
vector in 2,986/2,986 records. On all 2,406 cylinders it is perpendicular to the surface axis. The
first float, word `+100`, the other states, and the direction's exact general role remain open.

## NQ-045 — Does the bounding record survive into the legacy container?

INV-026 is verified on the 24 SolidWorks 2022 models only. EXP-060 showed the Parasolid layer is
identical back to 2011 while the container is not; the DisplayLists side has not been checked at
all, because `parser/v0.2` rejects legacy files before reaching any face record.

The legacy corpus is geometry-matched (`C22`/`C25`/`C26` to `C00`/`C13`/`C04`), so if the legacy
per-face record can be located, the bounding box is an ideal first probe: its values are known in
advance from the model dimensions, and the two self-consistency relations hold or they do not.

**Date raised**: 2026-09-21 (EXP-061).

## NQ-045 — RESOLVED, 2026-09-21 (EXP-064)

**Yes, unchanged.** The legacy stream `DisplayLists__ZLB` inflates in 25/25 files and carries the
same 132-byte record at the same offsets. Located by arithmetic alone — no parser, no walker,
which legacy makes unavoidable since `parser/v0.2` rejects these files outright.

| check | result |
|---|---|
| files yielding at least one record | **25/25** |
| bounding records found | **145** |
| `min <= max` on all axes (not a selection criterion) | **145/145** |
| record count == native face count | every model cross-checked against the build log |
| legacy box == modern box, geometry-matched | **21/22**, to 1e-6 m |

Boxes are correct against dimensions known in advance: `C00` `[0,0.01]³`, `C01` `[0,0.02]³`,
`C02` translated 50 mm, `C14` sphere `±0.005`, `C15` torus `±0.007 / ±0.002`.

INV-026 is a **format property**, not a SolidWorks 2022 property — it survives a complete
container change. Analytic per-face geometry is readable out of 2011 files today with no legacy
DisplayLists parser, extending EXP-060's conclusion from the Parasolid layer to the tessellation
container.

The single cross-era disagreement is `C16_loft_spline`, independently confirming EXP-063: the
spline box is padded in both eras, ~7.0 µm in 2011 and 1.036515329e-5 m in 2022 — the latter
being EXP-063's figure reproduced without OpenCascade or STEP.

## NQ-046 — What is the configuration-level bounding record for?

EXP-064 found a second record class at the INV-026 layout: one per configuration, preceded by the
configuration name in UTF-16LE, carrying that configuration's overall box. Present in 45/45 modern
files (1 in 43 files, 2 in 2 files); the box equals the union of that file's face boxes in 45/47.

Open: whether it also exists in the legacy container (the legacy scan found 145 records equal to
the face count, with no surplus, suggesting it may not), and whether the two-record files are
genuinely multi-configuration.

**Update, 2026-11-05 (EXP-091):** The record is an overall saved-display envelope. Its MFC UTF-16
configuration name ends eight bytes after the record begins. This identifies 113 records in 113 of
166 readable modern files; 112 equal the union of the saved face boxes. One is larger than both the
display and active native body. No record with this signature occurs in 36 readable legacy files.
The earlier 47-record count included two arithmetic matches that were not configuration records.
What remains is the lone broader envelope and the version/layout reason many older modern files do
not carry the record.

**Update, 2026-11-05 (EXP-092):** The outlier contains eleven framed Parasolid sections. Ten
independent bodies parse: the active body, the zero-face ghost bodies, and eight one-face
ResolvedFeatures snapshots. Their combined point box equals the active/display extent; 147,600
samples across their decoded edges stay in the same box. The eleventh section is the Partition
delta program. No decoded point or sampled edge reaches the wider envelope, but this does not
distinguish a stale envelope from sketch, reference, or other display-level geometry.

**Update, 2026-11-05 (EXP-093):** The older absence has a clean declared-version boundary. None of
42 modern files at DisplayLists versions 3800–12000 has the named envelope; all eight version-13000
and all five version-14000 files do. At version 13000 or later, 113/124 files have it. Among files
with parsed faces, all 97 single-configuration files without LocalBodies carry the record. All eight
later readable omissions have LocalBodies or multiple configuration IDs, though those properties do
not force omission. The exact later inclusion rule and the lone broader envelope remain open.

**Date raised**: 2026-09-21 (EXP-064).

## NQ-047 — ANSWERED 2026-09-21 (EXP-065): the premise was wrong

**C04 is not an outlier; it is a different model.** Its feature tree is
`Sketch1, Boss-Extrude1, Sketch2, Cut-Extrude1`. C05, C06 and C11 all read `Cut-Extrude2` — and a
tree whose only cut is numbered 2 is one where a `Cut-Extrude1` existed and was deleted. Those
three share an edit history; C04 is the cleanly built one.

The 2011 corpus is the control: there all four are `Cut-Extrude1` and all four read **297**. Same
topology throughout, identical build-log volume. Where history matches, Z matches.

This also withdraws EXP-060's position-sensitivity claim: C05, C06 and C11 differ from each other
in both hole size and position and all read 286. Z is sensitive to **feature history**, not to
feature position. Excluded by the same experiment: byte count, content count (identical file
lengths and integer counts, and C04 has *less* content with a *larger* value), and the ID
allocation ceiling (falsified by C15, dense prefix 57 against Z 44, and C16, 369 against 355).

Eleven structural candidates scored 0/24 and 0/25 against both corpora. See
[EXP-065](evidence/2026-09-21_v0.4.9-EXP065.md).

## NQ-047 — original question (superseded)

`C05`, `C06` and `C11` all read 293; `C04` reads 316, though the build log records identical
volume and identical build settings to `C06`. In the legacy corpus all four read 297. This single
outlier is the only thing standing between the `Z+3` field and a clean topology-determined count
across both eras. Resolving it would settle NQ-043's direction.

**Date raised**: 2026-09-21 (EXP-064).

---

## NQ-048 — What are the 1-face ResolvedFeatures bodies, and the remaining section framing bytes?

EXP-074 decoded the partition section frame (`u32le size | GUID | u32le inflated | u32le compressed | zlib | 8 bytes`)
and found it outside the Partition streams.

1. **Answered for decoded owners (EXP-089).** The controlled sections sit inside face-attached
   `sgSketch` objects (`onPlane=0`) and store a snapshot of the selected support face at that point in
   feature history. C04 stores the untouched square top face, not its circular sketch region; C07's
   second sketch stores the same face after the first hole. Thirteen of the original 36 sections map
   directly; the other 23 lie after a feature-reader stop. The common section prefix is not an owner
   tag: an online counterexample places the same one-face record family in `moSingleFaceRef_w`.
2. **LocalBodies 64-byte prefix** (PTC only): `01000000`, `fffeff13` + UTF-16LE `PTC GE8080-8.stp<1>`, then fields
   including `0xf535`/`0xf530`. n = 1; an imported-body model with a second import would discriminate.
3. **The 8 trailing section bytes** are zero in 242/242 sections. Zero on every input tells us nothing about their
   role; a file where they are not zero is needed.

**Update, 2026-11-05 (EXP-091):** LocalBodies framing is decoded across 41 streams: 281 named
entries own 289 section frames and all streams end exactly. Two entries own multiple frames and use
a ten-byte continuation header. The two sections over 1 MiB contain 48 and 205 zlib chunks; all 540
chunks across the survey validate. The eight-byte tail remains zero in 289/289 LocalBodies
sections. The remaining format work is naming the 10- and 18-byte entry-header fields. A nonzero
tail would still be needed to name the tail's intended role.

**Update, 2026-11-05 (EXP-092):** The layouts are now bounded. The old 10-byte header is
`u32 flag | u8 0 | u32(first section size + 5) | u8 0`. The 18-byte form prepends a reserved zero
word and an exact section count; its two multi-section controls advertise 2 and 8. The flag is one
on eight single-solid entries, but zero also occurs on solid entries and cannot yet be named. The
always-zero section tail also remains open.

**Update, 2026-11-06 (EXP-096):** The entry flag mirrors body inclusion with no contradiction on
282 decoded bodies. All eight flag-1 entries carry `BODY_IN_LIGHTWEIGHT_PERM=0`; flag-0 covers 258
bodies with value 1 and 16 where the attribute is absent, which EXP-084 established as the included
default. Seven unread node-type-68 payloads are all flag zero. The flag marks exclusion from the
lightweight permanent body set; the reason for exclusion is not encoded here. Only the always-zero
section tail remains from the current framing question.

**Date raised**: 2026-09-29 (EXP-074).

---

## NQ-049 — Production-only geometry: INTERSECTION curves, curveless edges, swept and blended surfaces

EXP-075 shows the decoded body equals SolidWorks' STEP export on every type the controlled corpus
contains. The 21 original parts additionally use:

- `INTERSECTION` curves: 265 edges, plus 16 trimmed ones;
- edges with no curve whose fins carry trimmed curves: 27;
- `SWEPT_SURF`: 311 faces, all Dekor;
- `BLENDED_EDGE`: 33 faces.

None has a STEP export to compare against. They can be checked against the display mesh, as in
EXP-074, once evaluated. A controlled model per type, exported to STEP the same way as C13–C16,
would settle each one directly.

**Located, 2026-10-03 (EXP-077).** INTERSECTION = two surfaces + a CHART of exact points (on both
surfaces to 3e-15 m) + two LIMITs. Curveless edges are tolerant edges: one 2D SP_CURVE per fin,
agreeing within the edge tolerance. What remains is writing them and evaluating SWEPT_SURF and
BLENDED_EDGE. chainwheel (pre-2011) adds 120 more INTERSECTION curves.

Since EXP-076 these are also what stands between the real parts and exact STEP: INTERSECTION
curves block distributor, Helical Bevel Gear, Pocket Wheel and USB hub BOTTOM; curveless edges
block Dekor and USB hub TOP. Those 6 fall back to the display mesh. An INTERSECTION curve can be
written to STEP as a B-spline through its stored chart points, or as an `INTERSECTION_CURVE` of its
two surfaces; either needs the chart decoded and checked against the mesh first.

**Not blocked** for the display-mesh check. Controlled models need SolidWorks.

**Date raised**: 2026-10-03 (EXP-075).

---

## NQ-049 — resolved for the corpus, 2026-10-04 (EXP-078)

INTERSECTION curves, tolerant edges, SWEPT_SURF (linear extrusions) and BLENDED_EDGE (rolling-ball
blends) are evaluated and written; all 10 real parts with a solid export exact STEP. Open within it:
only one `E`-type blend and one radius-0 support exist; no swept surface with a non-planar section;
no tolerant edge on a cone or sphere. A controlled model per case would settle each.

## NQ-050 — Which feature owns each ghost-partition body, and what is the default origin vertex?

**Status**: Answered for the controlled corpus and helical gear (EXP-088).

EXP-078: `Config-0-GhostPartition` holds wire and sheet bodies (`body_type` 2 and 3) that coincide
with feature inputs: C16's two loft profiles and their planes, Helical Bevel Gear's section planes
and circular wires, Pocket Wheel's conical sheet and wires. 61 files hold only one wire body made of
a single vertex at the origin (INT attribute 10001; six of them, 10001–10006, in distributor).

`GHOST_REF_BODY_ID_2001` equals the first u32 of the feature component block. All 54 controlled
bodies and all seven helical-gear bodies join uniquely. Edge-free points name the Origin feature;
the other controlled bodies name loft profile sketches. This proves reference ownership, not which
operation created the body. Why one gear plane and Pocket Wheel's cone match no part surface remains
open, as do the other six component words; EXP-089 finds those words zero in 862 of 863 reachable
blocks and one unexplained flag in a gear face reference.

**Date raised**: 2026-10-04 (EXP-078).

## NQ-051 — 231 interior and 11 boundary display vertices off the exact surfaces

**Status 2026-11-24 (EXP-113)**: On cylinder and cone faces the off boundary vertices are of two
kinds: chord points (the bulk, on the straight chord and off the edge curve) and edge-curve points
of tolerant B-spline edges (the off-chord ones, on the edge curve to 1.4e-9 m in `d0d61cde`).

**Status 2026-11-23 (EXP-105 blind checks)**: On cylinder and cone faces, no interior vertex is off
beyond float32 rounding (0 of 23,700 off vertices at 1e-7 m in 44 parts), so the interior ones
counted here are probably rounding on those surface types. Still open: B-spline and other faces,
and the 41 off-chord and 27 unshared boundary vertices EXP-105's checks list.

EXP-078 explains every other off-surface display vertex (7,065 boundary chord points). The rest:
Dekor 59 (cylinder 46, B-spline 13; up to 25 µm), chainwheel 57, Helical Bevel Gear 47, USB hub TOP 38
(plus 2 boundary), Pocket Wheel 27, distributor 3, chainwheel 9 boundary. Candidates: interior
points SolidWorks moved for mesh quality after sampling, or float32 rounding chains on long strips.

**Date raised**: 2026-10-04 (EXP-078).

## NQ-052 — d0d61cde's edge 7 is 37 mm off its curve

**Status**: Answered (EXP-085). node_ids are unique per body, not per partition: the solid and four
reference sheets each have an edge 7, and the model keyed edges by node_id, so the solid's edge
took a sheet's line. Keyed per body, the part resolves.

EXP-084: `d0d61cde` (2023) reads, and which bodies count is settled (BODY_IN_LIGHTWEIGHT_PERM),
but resolving the partition fails on edge node_id 7, a line between a B-spline face and a plane,
whose two vertices are 3.73e-2 m off the line. Either the line isn't the edge's real curve, or the
vertices are read from the wrong nodes. Blocks exact STEP and B-rep triangulation for this part.

**Date raised**: 2026-10-27 (EXP-084).

## NQ-053 — The active configuration in files without Config-N-ModelHeader

EXP-084: from about SW2020 on, Header2 copies the active configuration's ModelHeader. Twelve
earlier modern files have no ModelHeader streams, and their Header2 matches no `Contents/Config-N`.
The reader falls back to the lowest N. Candidates to check: CMgr / CMgrHdr2, `Config-N-Preview`
(only some configurations have one), the order of `docProps/Config-N-Properties.xml`.

**Status: answered for conversion geometry (EXP-094), 2026-11-05.** Six of the twelve files have
only one partition. In all six multi-configuration files, display face count plus the union of
saved analytic face bounds selects one native geometry. `cut-z18` selects Config-268 instead of the
lowest Config-0; `cut-z071` selects Config-21 instead of Config-1. The other four files have tied
IDs, but every tie produces byte-identical normalized STEP, so the active name remains ambiguous
while the conversion shape does not. The smallest rejected-box gap is 0.1 mm.

**Date raised**: 2026-10-27 (EXP-084).

## NQ-054 — head_back: 535 B-rep faces, 532 drawn

**Status**: Answered (EXP-087). The 2013 display mesh is 12 model changes stale
(`DLUpdateStamp=107`, `ModelStamps=119`); the B-rep is valid and the 2026 re-save redraws all 535
faces at stamp 119.

EXP-084: `82981f2a` (2013, OLE2, 144 OFFSET_SURF nodes). Which 3 faces have no tessellation, and why.

**Date raised**: 2026-10-27 (EXP-084).

## NQ-055 — XT types 85, 87, 88, 89

POINT, AXIS, TAG and DIRECTION_VALUES have their 2006-reference layouts in the reader but occur in
no part so far. Verify by traversal when one turns up.

**Date raised**: 2026-10-27 (EXP-084).

## NQ-056 — What makes a save rewrite the DisplayLists stream?

EXP-085: in 18 of 175 files the DisplayLists version is an earlier release in the file's History
than the last save (`4febfc67`: DL 3800, last saved 2024). Community re-saves in 2026, and a save
as 2025, all rewrote it. Candidates: whether the part was rebuilt before saving, whether the
display data was loaded at all (large-assembly or lightweight mode), the system option for saving
tessellation. Settle it by saving one old part both ways in a current release.

**Date raised**: 2026-10-28 (EXP-085).

## NQ-057 — B-rep triangulation: 32 online parts with open or repeated edges

**Status**: To fix. Next up when work resumes (see RESEARCH_HANDOFF.md).

EXP-085 section 7: the B-rep resolves on all of them, so the triangulator is at fault. 10 have only
repeated edges (`14f9214b`, whose cone faces overlap themselves, `85aabbde`, `4febfc67`). The
worst have thousands of open edges (`03764871`, `d8206ed0`, `ceefa2a9`, `8cd79ff5`). List in
`scripts/EXP085/tess-after.txt`.

**Date raised**: 2026-10-28 (EXP-085).

## NQ-058 — Five online parts still don't resolve

**Status 2026-11-01 (EXP-086)**: four fixed (`d2515121`, `3c4752f1`, `0739c559`, `82981f2a`).
`82981f2a` (head_back) needed offsets on the side their sense gives, B-splines extended past their
edge, closed spines and contact rings, wrong-branch points dropped near T limits and tolerant
vertices handled. An earlier note here said one of its faces ran past its spine's T limit; that
was wrong. Still open: `2f121983` (blend spine on two offset swept surfaces, the foot jumps near
the start).

**Status 2026-11-22 (EXP-103)**: `2f121983` still stops, now with "no foot on offset5790 x
offset5789 settled (8.7e-4 m off its normal)". The corrector checks its foot since EXP-103, where
before it carried the bad point on until the march gave up. Whether this is the same foot jump
near the start hasn't been checked.

EXP-085 section 7: `2f121983` and `d2515121` (intersection march doesn't reach the end),
`3c4752f1` (surfaces tangent along the edge, no common point within 3.1 µm), `0739c559` (blend
support face not found), `82981f2a` (interpolation band). Nine more take over two minutes.

**Date raised**: 2026-10-28 (EXP-085).

## NQ-059 — Decode the displayed-dimension placement record without scanning

**Status**: Active. EXP-089 maps 100 records in 51 files into 13 observed lengths from 308 to 587
bytes. Four common SW2011/SW2022 families grow by two bytes, but the first changing byte behaves
like an ID or variant rather than a byte count. The reader still scans forward to
`moFavoriteHandle_c`. A bounded parser must cover every family and reject truncation before the
scan can be removed.

**Evidence**: [EXP-089](evidence/2026-11-05_v0.5-EXP089.md),
`evidence/scripts/EXP089/dimension-placement/`.

## NQ-060 — Where is the modern per-feature Created/Modified history?

**Status 2026-11-23 (EXP-111)**: Mostly answered. Modified is a FILETIME at tail offset 46 of every
feature node, and Created is a unix-second stamp in each History-folder item. Blind-checked:
Modified holds. Still open: whether the History stamp is Created or a first touch, and the sketch
case against the SW2011 log.

**Status**: Open. EXP-088 proves Biography is save-environment history: release/build, paths,
locale and time snapshots. It is not the feature-operation log that older files expose. Search the
modern feature and configuration archives for a record that varies per feature and agrees with the
older Created/Modified data; do not infer it from Biography timestamps.

**Evidence**: [EXP-088](evidence/2026-11-05_v0.5-EXP088.md),
`evidence/scripts/EXP088/history/`.

## NQ-061 — Blind disprove check of the container directory

**Status 2026-11-23**: Answered. The rerun holds on 178 modern files, and Python's zipfile and
unzip read every file once the disguise is undone (EXP-112, "Blind checks"). Left over: headerless
streams under about 90 compressed bytes can't be ruled out by a raw scan.

**Status**: Open. EXP-112's prove agent held the directory on 181 of 181 modern files. The disprove
agent stopped at the usage limit with no verdict; its partial outputs agree so far
(`scripts/EXP112/disprove/t1.out`, `t2.out`). Rerun it blind before the directory counts as
verified. Attacks to cover: a file where zero or two end records pass, a valid stream outside the
directory, how often random bytes pass the position rule, a crafted file where an imitation passes
first when scanning backwards.

**Evidence**: [EXP-112](evidence/2026-11-09_v0.5-EXP112.md).

**Date raised**: 2026-11-09 (EXP-112).

## NQ-062 — How the signatures follow from the key

**Status**: Open. Bytes 0–3 select the local, central and end signatures: 15 of 15 pairs of
unrelated files that share them share all three signatures, which puts the key count near 1,000.
162 of 163 keys are four successive `rand() & 0xff` of the Microsoft C runtime; `82 5d 07 04` isn't.
Ruled out: XOR, rotate, shift and other GF(2)-affine maps, `a·x + c mod 2^32`, the same `rand()`
stream within 20,000 calls either side, MD5/SHA of the key, common generators seeded with it.
Guess, not checked: a fixed table of about 1,000 entries in SolidWorks. A reader doesn't need the
map, since it finds the directory without the signatures. Settle it by finding the table, or by
a save that reuses a known key with a different signature.

**Evidence**: [EXP-112](evidence/2026-11-09_v0.5-EXP112.md), `scripts/EXP112/table.json`.

**Date raised**: 2026-11-09 (EXP-112).

## NQ-063 — The 4 bytes at the ZIP time/date position

**Status**: Open. Local header +10 and central record +12 hold the same 4 bytes in 7,895 of
7,895 entries. A file has 2 to 44 distinct values, and only 2,474 of 7,895 read as valid DOS
time/date, so they aren't plain DOS time. Check whether they group by stream type, by save, or
by the key, and whether a re-save changes them.

**Evidence**: [EXP-112](evidence/2026-11-09_v0.5-EXP112.md), `scripts/EXP112/stamp.out`.

**Date raised**: 2026-11-09 (EXP-112).

## NQ-064 — The filler, the tail, and other document types

**Status**: Open. Filler sits before the first stream (255–900 bytes, a whole multiple of the
file's block size in 178 of 178), between some streams (85–100 bytes, one size per file), after
the real central records, and around the end record (220–798 bytes after it). Nothing in the
directory points into it. Still to do: decode its record shapes fully, say whether any reader
needs it, and run the directory rule on assemblies (.SLDASM) and drawings (.SLDDRW).

**Evidence**: [EXP-112](evidence/2026-11-09_v0.5-EXP112.md), `scripts/EXP112/filler.out`.

**Date raised**: 2026-11-09 (EXP-112).

## NQ-065 — head_back's T-limit blends within 1 µm of the T point

**Status 2026-11-26 (EXP-120)**: The same limit on intersection edges. `3c4752f1`'s two plane ×
blend edges (2.53e-8 and 2.03e-8 m) are within 9.8e-11 m of the exact curve from 0.1 µm off the
touching vertex; inside 30 nm the surfaces don't determine the curve (exact points 2e-7 m apart).
Open: whether the converter should report such a stretch instead of scoring its samples.

**Status**: Open. With the dense check, blends 9821, 10371, 9931 and 10129 report 1.54e-8,
1.48e-8, 1.48e-8 and 1.48e-8 m (10349 is 9.98e-9). Their spine curves are the same as on `dev` to
1e-13 m. Only the reported number changed. Both blind agents found the fits within 7e-10 m of the
exact spine over about 99.6% of each spine. The rest is the last few tenths of a micron before
the T limit, where the supports meet at 3e-5 to 6e-5 rad. There a 1e-12 m change in one surface's
distance moves the exact spine 2.4e-7 m, and the nested spines it depends on are fitted to only
1e-10 m. So neither 1.5e-8 nor the old 5.5e-9 m is a measured accuracy there. To answer it: fit
the nested spines much tighter, or find the T-point geometry in closed form, then measure that
zone. This is the near-T item from EXP-086 (blend 9931 up to 7.5e-8 m there).

**Evidence**: [EXP-103](evidence/2026-11-22_v0.5-EXP103.md), `scripts/EXP103/finish/blends-v*.txt`,
`spines.txt`, `scripts/EXP103/prove/`, `disprove/`.

**Date raised**: 2026-11-22 (EXP-103).

## NQ-066 — Edge 844's vertex pair, and edge 825

**Status**: Open. Edge 844 (head_back) is an SP_CURVE along one section of a fitted blend. Its two
vertices (tolerances 2.0e-5 and 2.2e-5 m) lie on sections 1.0e-5 apart in u, about 1.14e-6 m
along the spine. The best single section misses both by 5.7e-7 m. Either our fitted blend's
sections are skewed from Parasolid's by about that much, or a vertex is off by that much within
its tolerance. The free-end rule now handles it, but which one it is isn't known. Edges 825 and
735, the other freed blend edges (gaps 3.1e-7 and 6.0e-6 m, `finish/freed-corpus.txt`), haven't
been checked for the same pattern. SolidWorks 2026's
`.x_t` and STEP exports of head_back (`test files online/2013/exports-SW2026/`) may settle it.

**Evidence**: [EXP-103](evidence/2026-11-22_v0.5-EXP103.md), `scripts/EXP103/finish/e844section.out`,
`e844replay.out`, `e844tol.out`.

**Date raised**: 2026-11-22 (EXP-103).

## NQ-067 — Two vertices far outside their tolerance

**Status 2026-11-26 (EXP-122), corrected 2026-11-27**: both are converter errors. `f0b9a118` edge
152: the end projection on a thread settled a coil early; seeded by the file's trim it fits to
9.95e-9 m. `0739c559` edge 6075: its 2D u of -2.7e-17 made the B-surface extension take the
point as a corner and drop the cross-derivative; on the edge it fits to 7.59e-9 m. (The first
status said 6075 depended on Parasolid's unknown extension; the blind prove agent found the
rounding.) Both fixes wait for their sweeps.

**Status (2026-11-22)**: Open. With a pinned end's gap counted, two online parts have an SP_CURVE vertex far
off its curve:

| part, edge | vertex off its curve | edge tolerance | vertex tolerance |
|---|---|---|---|
| `0739c559` edge 6075, on an offset | 1.57e-4 m | 1.0e-5 m | 4.8e-5 m |
| `f0b9a118` edge 152, on a B-spline | 4.49e-4 m | 1.0e-6 m | 1.0e-6 m |

Both parts now refuse exact STEP (the 1e-6 m limit, EXP-085), where `dev` wrote a file with a
hook in that curve. Which is wrong, the vertex, the SP_CURVE or our reading of its surface, isn't
known. `f0b9a118` is one of the five parts with vertices 0.1 to 1 mm off thread and degree-1
surfaces, so edge 152 may be one of those. `0739c559` is new. Check the surface evaluation at
those points first (an offset's side and a B-spline's extension have both been wrong before).

**Evidence**: [EXP-103](evidence/2026-11-22_v0.5-EXP103.md), `scripts/EXP103/finish/overbar.out`,
`overbar-final.out`.

**Date raised**: 2026-11-22 (EXP-103).

## NQ-068 — Gaps at intersection-edge ends

**Status**: Open. A pinned SP_CURVE end now counts its distance from the curve in the fit error
(EXP-103). Intersection edges keep their own rule: the polyline's end moves to the corrected
point only when that is within a quarter of the chord. A vertex further off than that stays at
the polyline's end and its gap isn't counted. How many intersection edges in the corpus end
further than 1e-8 m from their vertex hasn't been measured. Measure that, then decide whether the
gap should count the same way.

**Evidence**: [EXP-103](evidence/2026-11-22_v0.5-EXP103.md), "Not checked yet".

**Date raised**: 2026-11-22 (EXP-103).

## NQ-069 — `f666f342` (head_face) doesn't resolve in 2,400 s

**Answered for time 2026-11-26 (EXP-119)**: plain feet on B-surface 15500 never met their stop test
and fell back to grid searches inside nested blend spines. With a spatial stop the part resolves in
2,700 to 3,200 s. Its over-bar fits were three converter errors on SP_CURVEs (EXP-121, fixed) and
what NQ-076 and NQ-077 list. The lead below was not the cause: faces 2516 and 12990 are cylinders
bounded by exact circles and one intersection edge each, fitted to 1.81e-11 m (`scripts/EXP121/bore.out`).

**Lead 2026-11-26 (EXP-118, not tested)**: faces 2516 and 12990 have a second loop that doesn't go
round their bore, so they have no bottom over 264°. Whether the resolve stalls there isn't known.

**Status**: Open. The part entered the sweep after EXP-086. It times out at 2,400 s on `dev` and on
the EXP-103 code, so there's no error to look at yet. Find where the time goes first.

**Evidence**: [EXP-103](evidence/2026-11-22_v0.5-EXP103.md), `scripts/EXP103/finish/sweep-dev.txt`,
`sweep-final.txt`.

**Date raised**: 2026-11-22 (EXP-103).

## NQ-070 — The dense fit check's cost

**Partly answered 2026-11-26 (EXP-119)**: after the stop-test fix the spring `5f8e9db3` takes 8 s
(50 s before, 19 s before the dense check), Carter2019 1 s, `073482d3` 20 s, the 101 parts
resolved in both sweeps 1,140 s instead of 1,325 s. Much of the slowdown was grid searches, not
dense rounds. `3c4752f1`, `0d68d32d` and `d799e9a3` haven't been timed on their own since.

**Status**: Open. Over the online sample the total time rose 6% (1,417 to 1,496 s), but parts with
many fitted intersection curves are 2.6 to 3.3 times slower: `3c4752f1` 4 to 13 s, `0d68d32d` 18 to
56 s, `d799e9a3` 19 to 57 s, the spring `5f8e9db3` 19 to 50 s. Each dense round evaluates 8 exact
points per interval, and a fit goes back to cheap rounds each time a dense round splits something.
Where the time goes (how many dense rounds, how many exact points) hasn't been measured. Find a
cheaper check that still finds edge 826's error and the test bump in `test/fit.test.js`.

**Evidence**: [EXP-103](evidence/2026-11-22_v0.5-EXP103.md), "Sweep of the online sample".

**Date raised**: 2026-11-22 (EXP-103).

## NQ-071 — Face metadata in the other two record layouts

**Status 2026-11-24 (EXP-116)**: Layout C answered and in the converter: 4,484 faces in 24 files now
have IDs and tags, all joining a native face of the matching type. Layout B has no ID or tag in its
display record; where those 190 faces' IDs live, if anywhere, is still open.

**Status**: Open. Two blind agents (EXP-099 and EXP-110 checks, 2026-11-23) found the same faces the
converter's display reader can't read past the bounding record:

| layout | files | faces | difference |
|---|---:|---:|---|
| B | 3 | 190 | a 140-byte bounding record, with an extra float64 at +92 equal to twice the radius |
| C | 18 | 4,432 | SolidWorks 2025 and 2026 saves: +128 is 0, +132 is 1, then a `(12,100,2)` array; no `(8,100,2)` array; the id/tag block sits 16 bytes earlier |

On layout C, one agent read a valid tag and zero reserved words on all 4,432. The converter keeps
the mesh but has no face ID or tag for these faces, so the display join and the inspector lose them.
Next: confirm both layouts with an own reader, add them to `src/display.js` with tests, and recount
the join. The SW2026 re-save of head_back is a layout C file with a matching older save.

**Evidence**: [EXP-110](evidence/2026-11-09_v0.5-EXP110.md) and [EXP-099](evidence/2026-11-09_v0.5-EXP099.md), "Blind checks".

**Date raised**: 2026-11-23.

## NQ-072 — Boundary cycles on seam faces

**Status 2026-11-24 (EXP-117)**: Answered. Chainwheel's 141 faces came from a reader error in
control-0 strips; all 189 close now and match the native loops.

**Status 2026-11-24 (EXP-115)**: Answered for modern files. Seams, slits and touching loops are
walked through the triangle fans; all 159 modern faces get cycles, and the 20,788 faces handled
before are unchanged. Left: 141 faces in chainwheel (pre-2011), where a boundary chain ends at a
vertex.

**Status**: Open. `src/display.js` reports "Ambiguous boundary graph; cycles not inferred" on faces
where both fins of an edge are on the same face: 24 faces in `ef1d5cfe`, 9 in `2f121983`, 1 in
`0132519a`. Their boundary vertices are still on Block1 edges, but no cycle is built, so anything
that uses `boundaryCycles` treats them as interior. Decide how to split the graph at a seam.

**Evidence**: [EXP-105](evidence/2026-11-09_v0.5-EXP105.md), "Why the agents' interior counts differ".

**Date raised**: 2026-11-23.

## NQ-073 — Four cone faces whose normals disagree with the converter

**Status 2026-11-24 (EXP-114)**: Answered, no converter error. They are drill-point cones and every
mismatch is a copy of the apex vertex, where a cone has no single normal. The display vertices lie
on the converter's cone within 5.8e-10 m.

**Status**: Open. In "distributor main boss rev a", faces #21, #24, #27 and #30 have display normals
62 degrees from the converter's exact cone normal (EXP-110 disprove check). Either the converter's
cone-normal convention is wrong for these cones or the join picks the wrong face. A wrong normal
could also mean a wrong cone, which would matter for exact STEP.

**Evidence**: [EXP-110](evidence/2026-11-09_v0.5-EXP110.md), "Other notes".

**Date raised**: 2026-11-23.

## NQ-074 — Bounds word +100 and the cone cosine

**Status**: Open. +100's high 16 bits change with every save; its low 16 bits group faces by the
feature that made or trimmed them on the controlled models (one blind agent). Check that against
feature ids from the feature tree. Separately, the cone cosine s is never below the cosine of the
widest normal and usually above it; the 90 degree fillet of C03 stores 40.455 degrees for a 45
degree half-arc, a fixed target for working out the rule.

**Evidence**: [EXP-110](evidence/2026-11-09_v0.5-EXP110.md).

**Date raised**: 2026-11-23.

## NQ-075 — Display edge ids shifted from the native node ids in two 2013 files

**Status**: Open. In `f666f342` the display's edge ids equal the native node ids up to 9087, are one
lower from 9541 to 9601 and one higher from 10899. Both count the same 1,810 edges, and the shifts
fall in id ranges with no edge. head_back (`82981f2a`, 2013) shifts by 0, −1, −4, −9 and −44, the
other way, and its mesh isn't the same geometry as its body (532 faces against 535). camera_support
(2013) and two 2014 files don't shift. Neither file has a second B-rep copy, the `(deltas)` section
isn't a body, and ResolvedFeatures gives the same shifts. The legacy tail's u32 at offset 82 is the
face id on 357 of 732 faces of `f666f342` (the 96-byte tails), shifted the same way; check it on
the other pre-2014 files and find where it sits in the longer tails. A converter join by that id
would need a geometry check for the shift. Two 2011 files match no edge within ±12, unexplained.

**Evidence**: [EXP-118](evidence/2026-11-26_v0.5-EXP118.md), "Display edge ids off by one".

**Date raised**: 2026-11-26.

## NQ-076 — Parasolid's (u, v) on a rolling-ball blend, and the diagonal edges that need it

**Status 2026-11-29 (EXP-121's blind check)**: v answered. v = 0 is at support 1 when the blend's
spine sense is '+' and at support 0 when it is '-' (66 of 66 blends by the disprove agent, 45 of 45 in
`scripts/EXP121/vsense.out`). For u, fitted per blend u = a + k s with k 1.0012 to 1.0087 and a not 0
(6.9e-3 against s = 2.9e-3 at face 13093's start), and not linear (2.5e-5 m residual on 15483). The
trims of SP_CURVE fins give exact (u, s) pairs to test candidates on. Still open: what u is, then
the three edges.

**Status**: Open. An SP_CURVE on a rolling-ball blend is a 2D curve in Parasolid's own blend
(u, v). Measured on 57 edges of head_face and head_back (EXP-121): v is the angle across the
section as a fraction, from one support, the same support for every edge of a blend (15 blends
start at support 0, 18 at support 1); u is within 0.08 to 0.23% of the spine's arc length in metres
on 11 long edges, 1.3% on edge 1232, and off by up to 62% on the three shortest. Not good enough to
place a point to 1e-8 m. Three head_face edges need it: 1171, 11067 and 11272 cross from one
section to another (9.8e-5, 8.6e-5 and 3.8e-6 m re-anchored), and their other fins are on blends
too, so the EXP-121 fin fallback can't help. To answer: find what u is (arc length of which curve,
the spine's chart, the contact curve, a reparametrised spine) and what decides v's starting
support, from blends with many SP_CURVE edges; then map those three edges exactly.

**Evidence**: [EXP-121](evidence/2026-11-26_v0.5-EXP121.md), `scripts/EXP121/uv_poppy.jsonl`,
`uv_poppy.summary`, `sect.out`, `fins.out`.

**Date raised**: 2026-11-26.

## NQ-077 — head_face's other fits over the bar

**Status 2026-11-29 (EXP-126)**: committed with EXP-123 as converter ddbfd8f. The narrowed
version's 1.57e-3 m edge (1371) and the contacts at spine t 0.68 to 0.70 were one error, plain feet
next to the support's range edge that stopped short of a foot; following them on with the free
Newton, faces 2664 and 13194 fit to 6.645e-8 m, their spine's error. Sweep: nothing worse. Left
over the bar: the spine's 6.6e-8 m, the six intersection edges and the edge gap. (Corrected
2026-11-29 by the blind check: radially the faces are within 9.8e-9 m; their boundary rows slide
along the arc by 1.8e-7 m inside the face, which the converter's radial check can't see, EXP-127;
the 6.645e-8 m is the spine fit's error within about 2 µm of its T limit, outside the face, and
over the face the spine is within 1e-9 m.)

**Status 2026-11-29 (EXP-123)**: the two blend surfaces were the converter's plain foot diverging on
supports that curve at 0.5 mm under a 2 mm ball, and a missing cross-derivative term past a corner
of a B-surface's range. With both fixed (the away step only inside the knot range) faces 2664 and
13194 fit to 1.03e-7 m. Not committed: the sweep makes a head_face edge 1.57e-3 m, against
9.76e-5 m on main, and is being looked for. Left over the bar on these two faces: the contacts at
spine t 0.68 to 0.70, near the end, 1.2e-7 to 2.6e-7 m off the radius at a support's range edge
(lead: take the contact at the (u, v) of the ball centre's foot on the support's offset), and the
spine's own 6.6e-8 m, where the supports are 0.04 to 2 degrees from tangent. The intersection
edges and the edge gap are not looked at yet.

**Status**: Open. After EXP-121, `f666f342` still has, besides NQ-076's three edges
(`scripts/EXP121/timing-f666f342-fins.log`, the resolve on converter 31a5f28):

| fit | error |
|---|---:|
| blend surfaces of faces 2664 and 13194 (mirror images) | 1.03e-4 m each |
| intersection edges 8840, 11916, 11891, 8832 | 1.19e-7, 6.21e-8, 6.10e-8, 3.85e-8 m |
| intersection edges 1479, 11416 (mirror images) | 1.02e-8 m each |
| largest gap between a tolerant edge's curve and its other face | 1.83e-5 m |

The largest gap was 108 m with only the per-face fits (`timing-f666f342-perface.log`); the contact
side and the fin fallback took it to 1.83e-5 m. Which edge that is, and whether it's inside its
tolerance, isn't checked. Check the blend surfaces first: 1.03e-4 m on a face fit is the size of a wrong spine range or a support
evaluated off its end. Then see whether the intersection edges are touching ends, like EXP-120's.

**Evidence**: [EXP-121](evidence/2026-11-26_v0.5-EXP121.md), [EXP-119](evidence/2026-11-26_v0.5-EXP119.md).

**Date raised**: 2026-11-26.

## NQ-078 — A blend fit's boundary rows and its contact edges against the exact contact

**Status 2026-11-29 (EXP-125)**: answered for head_face's blend 15483. Against the exact contact,
solved without the blend's spine: edge 11180 is 9.65e-9 m (the 4.87e-8 m was the fitted-spine
reference sliding along the contact at the edge's first point); the four boundary rows are 8.7e-9
to 9.6e-9 m, inside the bar; edges 11196 and 11197 are 1.28e-8 and 1.19e-8 m, because a re-anchored
contact edge was fitted to the row and inherited the row's error. Fitting the exact contact instead:
9.30e-9 and 7.43e-9 m (converter e67a7d4; both blind agents hold it; 7.27e-9 was at 201 points).
Left: whether `blendSurface` should check its rows against the contact itself: on faces 2664 and
13194 the rows are 1.8e-7 m off (EXP-127).

**Status**: Open. `blendSurface` measures a fit by the distance from the pipe round its spine. Its
comment says the boundary rows must lie on the supports and should be checked too, and no check
follows. Along a contact the pipe and the support are tangent, so a boundary row that has slipped
sideways shows in neither distance. EXP-121's blind agents measured head_face's contact edges on
blend 15483 against the exact contact (`scripts/blind-EXP119-121/`):

| edge | converter's fit error | prove agent, own exact evaluator | disprove agent, converter's fitted spine and contact |
|---|---:|---:|---:|
| 11178 | 8.50e-9 m | 8.98e-9 m | 9.05e-9 m |
| 11180 | 8.96e-9 m | 8.28e-9 m | 4.87e-8 m |
| 11196 | 9.67e-9 m | 1.28e-8 m | 1.31e-8 m |
| 11197 | 9.85e-9 m | 1.19e-8 m | 1.22e-8 m |

Where they disagree, near the start of face 13093's range, the prove agent found the fitted-spine
reference reading 4.9e-8 m against 1.1e-9 m from its own. So either the converter's spine of 15483
is about 5e-8 m off there (and its blend surface with it) or one of the two references is. Measure
that first, with a third method. Then add the boundary-row check and see what else it catches.

**Evidence**: [EXP-121](evidence/2026-11-26_v0.5-EXP121.md), "Blind check".

**Date raised**: 2026-11-29.
