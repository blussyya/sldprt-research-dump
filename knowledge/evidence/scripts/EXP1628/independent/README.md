# What the old 4.63 nm trace result measured

The two finite EDGE IDs 3123 and 3137 in Original 678a73af, save code 16000, had point-to-polyline interior maxima of about 4.630394655 and 4.630394651 nm in the archived EXP-1454 tangent-tight trace. The old summary did not retain which chart ordinal gave each maximum. Those measurements are neither exact surface residuals nor error bounds for the source curves.

Use all ten retained chart positions per EDGE and preserve the literal torus and cylinder words. On the exact cylinder generator through each saved azimuth, bracket a root of the signed torus minor-circle residual over a ±1 nm axial interval. A strict analytic derivative sign and opposite bracket signs prove exactly one root in each of those small intervals. Refine each to at most 10^-42 m. This uses directed interval evaluation and the actual tube-distance formula, not a quartic root count or a polyline trace. Bisection does not give a global uniqueness claim.

Among chart ordinals 1 to 8, both largest point-to-certified-root differences occur at ordinal 2: about 5.43 × 10^-16 and 5.36 × 10^-16 m. Ordinal 9 is the exact raw L-LIMIT word, not an interior witness. Its respective point-to-certified-root distances are about 5.43 × 10^-13 and 4.40 × 10^-14 m. The distance bound refers to a root at the same azimuth, not the nearest possible point of the support curve.

The stored T-LIMIT differs from the nearby actual EDGE vertex by about 6.80 × 10^-16 and 5.00 × 10^-16 m. The T-LIMITs and those actual vertices have strictly positive cylinder residuals and nonzero torus residuals before projection. The torus residual derivative is not sign-definite over the small generator bracket there. This probe does not certify a local simple root at either of these two tangencies. The opposite L-LIMIT is about 24.08 mm from the other EDGE vertex in each part; curve LIMITs are not the finite EDGE cuts.

Signed residuals, axial intervals and point-to-root distances are separate fields. No complete branch, output error or tolerance follows. No original point is projected as a correction; the projection only defines the comparison generator. Replay uses the EXP-1454 inputs and native EXP-1456 parameter reader. It requires mpmath. No display or Ghost stream is read.

    bash replay.sh "$READER" "$S" "$ORIGINAL" "$NET"
