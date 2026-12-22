# How SolidWorks stores a part in an SLDPRT file

A SolidWorks part can contain two shapes that disagree. In [one 2018 file](knowledge/evidence/2026-12-14_v0.5-EXP142.md), the sketch and solid describe a board 600 mm wide. The triangles saved for display show a width of 925 mm. Which one you read matters when you export the part.

This repository holds the test files and the measurements behind the [format notes](https://github.com/blussyya/sldprt-format-research). For the current command-line tools and tests, use [solidworks-converters](https://github.com/blussyya/solidworks-converters). The parsers and viewers here document earlier experiments.

## What the triangle tests cover

[EXP-130](knowledge/evidence/2026-12-14_v0.5-EXP130.md) compared the converter’s binary STL output with the triangle strips stored in 24 parts. All 10,874 triangles matched in order, including repeated triangles and vertex winding. Coordinates matched bit for bit in metres and after rounding to 32-bit floats in millimetres. The converter recalculates facet normals.

When a part has no saved mesh, the converter has to make triangles from the solid’s surfaces and edges. We haven’t verified that SolidWorks makes the same triangles. [EXP-137](knowledge/evidence/2026-12-14_v0.5-EXP137.md) lists the export settings needed to compare the two results on a rod with no display mesh.

These tests cover parts. We haven’t tested assembly conversion here.

## Reading the files

The [offset maps](knowledge/evidence/2026-12-17_v0.5-EXP186.md) cover 217 parts across 20 save codes. Look up a file by its SHA-256 to see its streams and the ranges still open.

Start with the [container and streams](knowledge/CONTAINER_AND_STREAMS.md) to locate the data. The [binary atlas](knowledge/BINARY_ATLAS.md) describes the records. For a STEP comparison against SolidWorks exports, see [EXP-076](knowledge/evidence/2026-10-03_v0.5-EXP076.md).

The [research handoff](knowledge/RESEARCH_HANDOFF.md) gives the background. Check the [dated experiments](knowledge/evidence/) for later findings and corrections.

## Licenses and test files

[CC BY-NC-SA 4.0](LICENSE) covers the research notes, results and original images. It also covers the controlled models and their exports in `test files new/` and `test files original/controlled/`. The code uses [Apache 2.0](LICENSE-CODE). Earlier releases under MIT or CC BY-SA 4.0 remain available under their original terms.

Third-party parts have their own terms. Don’t copy, redistribute or reuse the other parts in `test files original/`, their exports or their renders. [NOTICE](NOTICE) identifies them. For parts in `test files online/`, check the [source and license list](test%20files%20online/SOURCES.tsv). Owners can open an issue to request removal.
