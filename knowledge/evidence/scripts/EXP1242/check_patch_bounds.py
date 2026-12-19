"""Test whether the same tolerance requires each saved smooth chart grid."""
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
import json
import sys


def patch_error(major, minor, a, v0, v1):
    x0, x1 = (cos(a) * (major + minor * cos(v)) for v in (v0, v1))
    z0, z1 = (minor * sin(v) for v in (v0, v1))
    l = hypot(z1 - z0, x0 - x1)
    nx, nz = (z1 - z0) / l, (x0 - x1) / l
    d = nx * x0 + nz * z0
    out = []
    # For fixed v, the plane residual is monotone in cos(u), from cos(a) to one.
    for c in (cos(a), 1.0):
        phase = atan2(nz, nx * c)
        v = [v0, v1, *(phase + j * pi for j in range(-4, 5) if v0 < phase + j * pi < v1)]
        out.extend(abs(nx * c * (major + minor * cos(p)) + nz * minor * sin(p) - d) for p in v)
    return max(out)


def deviation(major, minor, u_span, v_span, v_start, u_intervals, v_intervals):
    a = u_span / (2 * u_intervals)
    dv = v_span / v_intervals
    return max(patch_error(major, minor, a, v_start + k * dv, v_start + (k + 1) * dv)
               for k in range(v_intervals))


def report(source):
    rows = json.loads(source.read_text())["rows"]
    known = []
    for f in rows:
        family = f["family"]
        if family == "cone":
            continue
        (outer, u), (minor, v) = f["raysMetresRadians"]
        origin = {"sphere":-pi/2, "torus":0, "quarter-torus":-pi}[family]
        un, vn = f["fixed"]
        budget = 0.05 * f["diagonalMetres"] / (6 + 1.6 * 46)
        measured = {}
        for x,y in ((un,vn),(un-1,vn),(un,vn-1)):
            err = deviation(outer - minor, minor, u, v, origin, x, y)
            measured[f"{x}x{y}"] = dict(maximumMetres=err, fits=err <= budget)
        known.append(dict(sha=f["sha"], family=family, budgetMetres=budget, grids=measured))
    return known


if __name__ == "__main__":
    print(json.dumps(report(Path(sys.argv[1])),indent=2,sort_keys=True))
