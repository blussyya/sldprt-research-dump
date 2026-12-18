from collections import Counter
import json
import sys

raw, native = [json.load(open(p)) for p in sys.argv[1:3]]
lookup = {(d, i): (c, o, states, rows) for d, i, c, o, states, rows in native['rows']}
counts = Counter()
rows = []
fields = []
for d, i, c, owner, _name, header, curves, proofs in raw['rows']:
    code, o, states, matches = lookup.pop((d, i))
    assert (code, o) == (c, owner) and len(curves) == len(proofs) == len(matches)
    counts['nativeStates'] += states
    fields.append([d, i, header, header + 2, 'curveCount'])
    out = []
    for curve, proof, match in zip(curves, proofs, matches):
        ep, number, ordinal, u, v, _xyz = curve
        at, end, e, kind, j, copies = proof
        assert ep == e and ordinal == j and match[:5] == curve[:5]
        hits = match[5]
        types = sorted({k[-1][0] for p in hits for k in p[3]})
        earlier = any(p[0] == 'Partition' and p[1] != 'final' for p in hits)
        final = any(p[0] == 'Partition' and p[1] == 'final' for p in hits)
        counts[str(c) + '.' + kind] += 1
        counts['anyNative'] += bool(hits)
        counts['earlier'] += earlier
        counts['final'] += final
        for term in types:
            counts[term] += 1
        fields.append([d, i, at + 4, at + 8, 'curveOrdinal'])
        fields.append([d, i, ep, ep + 4, 'curveEndpointSlots'])
        if copies:
            a, q, n = copies
            assert a + 26 == q and n == 2
            fields.append([d, i, a, a + 24, 'linkedEndpointCopy'])
            fields.append([d, i, q, q + 24, 'linkedEndpointCopy'])
        out.append([at, end, ep, number, ordinal, u, v, kind, copies, earlier, final, types])
    rows.append([d, i, c, owner, header, out])
assert not lookup
assert counts['anyNative'] == 22 and counts['earlier'] == 22 and counts['final'] == 13
assert counts['LINE'] == 18 and counts['TRIMMED_CURVE'] == 4
assert raw['counts']['exactInlineCopies'] == 8 and raw['counts']['samePairAtShift'] == 0
assert native['counts']['shiftedMatches'] == 0
print(json.dumps(dict(counts=counts, rows=rows, fields=sorted(fields)), indent=2, sort_keys=True))
