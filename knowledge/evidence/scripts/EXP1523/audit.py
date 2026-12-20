"""Count first-radius refusals. Keep BODY resolution separate from local tolerance."""
import collections
from fractions import Fraction
import json
import lzma
import struct
import sys


def read(name):
    return json.loads(lzma.open(name, 'rt').read())


def distance(row):
    mantissa, exponent = row['gapDyadic']
    return Fraction(int(mantissa)) * Fraction(2) ** exponent


prior = {(p['h'], p['config'], r['face']) for p in read(sys.argv[1])
         for r in p['rows'] if r['status'] == 'radius word differs'}
seen = set()
groups = {}
total = 0
for p in read(sys.argv[2]):
    a = groups.setdefault(p['group'], dict(faces=collections.Counter(), roles=collections.Counter(),
                          peers=collections.Counter(), signs=collections.Counter(),
                          parts=set(), distances=[], resolution=set(), seams=[],
                          sameBodyAlternatives=[], rejected=collections.Counter()))
    for r in p['rows']:
        k = (p['h'], p['config'], r['face'])
        assert k not in seen and k in prior
        seen.add(k)
        if 'measures' not in r:
            a['rejected'][r['status']] += 1
            continue
        m = [x for x in r['measures'] if distance(x)]
        assert len(r['measures']) == 2 and len(m) in (1, 2)
        assert all(bool(x['signed']) == bool(distance(x)) for x in r['measures'])
        if r['vertexFailures']:
            a['seams'].append([*k, r['vertexFailures']])
            continue
        assert not (r['swappedAxialRolesPass'] or r['reversedFaceSensePass'])
        a['parts'].add(p['h'])
        a['faces'][len(m)] += 1
        total += len(m)
        for x in m:
            body = struct.unpack('<d', bytes.fromhex(x['bodyResolutionBits']))[0]
            gap = distance(x)
            assert 0 < gap < Fraction(body) and x['bodyResolution'] == 'below'
            assert not x['hasRawVertex'] and not x['opposedPeerAlternative']
            assert x['archivedStatus'] == ['missing'] * 4
            a['distances'].append(gap)
            a['roles'][x['literalRole'] or 'none'] += 1
            a['peers'][x['peerType']] += 1
            a['signs'][x['signed']] += 1
            a['resolution'].add(str(Fraction(body)))
            if x['sameBodyAlternatives']:
                a['sameBodyAlternatives'].append([*k, x['edge'], x['sameBodyAlternatives']])
assert len(prior) == len(seen) == 2225 and total == 3479
for a in groups.values():
    a['parts'] = len(a['parts'])
    d = a.pop('distances')
    a['minMetres'], a['maxMetres'] = map(str, [min(d), max(d)])
    a['resolution'] = sorted(a['resolution'])
print(json.dumps(groups, sort_keys=True, indent=1))
