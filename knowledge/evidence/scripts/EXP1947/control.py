from fractions import Fraction as F
from math import nextafter, inf

def strict_window(x):
    """Use strict midpoints for nonzero binary64 and a singleton at zero."""
    x = float(x)
    if not x:
        return F(0), F(0), False
    v = F(x)
    return (F(nextafter(x, -inf)) + v) / 2, (F(nextafter(x, inf)) + v) / 2, True

def feasible(a, b, o, d):
    """Eliminate each origin coordinate, then t1, from linear inequalities."""
    rows = []
    for pa, pb, po, dj in zip(a, b, o, d, strict=True):
        dj = F(float(dj))
        seq = [(strict_window(pa), -dj, F(0)), (strict_window(pb), F(0), -dj),
               (strict_window(po), F(0), F(0))]
        for (lo, _, s), al, bl in seq:
            for (_, hi, t), ar, br in seq:
                rows.append((al-ar, bl-br, hi-lo, s or t))
    neg, pos, axis = [], [], []
    for a, b, c, strict in rows:
        if b > 0:
            pos.append((a/b, c/b, strict))
        elif b < 0:
            neg.append((a/b, c/b, strict))
        else:
            axis.append((a, c, strict))
    for a, c, s in pos:
        for b, d, t in neg:
            axis.append((a-b, c-d, s or t))
    lo = hi = None
    sl = sh = False
    for a, c, s in axis:
        if not a:
            if c < 0 or c == 0 and s:
                return False
        elif a > 0:
            v = c/a
            if hi is None or v < hi:
                hi, sh = v, s
            elif v == hi:
                sh |= s
        else:
            v = c/a
            if lo is None or v > lo:
                lo, sl = v, s
            elif v == lo:
                sl |= s
    return lo is None or hi is None or lo < hi or lo == hi and not (sl or sh)

assert feasible([1,1/3,0],[2,2/3,0],[0,0,0],[3,1,0])
assert not feasible([0,nextafter(1.,-inf),0],[1,nextafter(1.,inf),0],[0,1,0],[1,0,0])
