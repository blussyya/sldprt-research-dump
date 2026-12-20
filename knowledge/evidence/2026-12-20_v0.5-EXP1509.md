## One-sided offset at the interior knot of EDGE 11249

The proposed contact on f666f342, save code 6000, cannot join through the native parameter corner at u=0, v=0. At the exact u knot, neither one-sided offset meets the plane for occupied v between 0 and 1e−6. This is a local exclusion, not a claim that the plane and offset never intersect elsewhere.

The unmodified native degree-1 by degree-3 spline has an interior simple u knot at zero. The proposed finite span straddles it. Evaluate the left and right limit using the respective occupied knot spans and exact rational de Boor arithmetic. At the lower v boundary, the two source positions and v derivatives agree exactly, but the u derivatives differ. Their cross products are not positive multiples. The two one-sided offset positions at this same parameter differ by 1.41092e−16 to 1.41093e−16 m by outward interval arithmetic. Neither is claimed to be an actual plane-intersection root.

For both sides, the signed plane residual at v=0 is positive, between 2.11758236e−22 and 2.11758237e−22 m. Determine its sign independently by comparing the two rational contributions after multiplying by the positive normal length, squaring only when the signs are opposite. Over v in [0,1e−6], exact local Bernstein derivative hulls and outward arithmetic give a strictly positive plane-residual derivative greater than 0.0631952104 m per v parameter on both sides. Hence each one-sided plane residual stays positive inward from the occupied boundary. The two expected local roots cannot be found inside this strip, so there is no common local root to join at the knot. A rounded residual near zero or a sampled finite path is insufficient here.

No vertex was moved. No default tolerance, polynomial extension outside the occupied domain, smoothing across the knot, or global no-intersection claim is used. Native geometry remains the source.

Run with the pinned inputs of EXP-1448, EXP-1460 and EXP-1477:

    bash replay.sh "$READER" "$S" "$DUMP_ROOT" "$NET"

Raw input coordinates are regenerated only in a temporary file removed on exit. The proof stores IDs, native digest, exact comparison flags and rounded interval bounds.
