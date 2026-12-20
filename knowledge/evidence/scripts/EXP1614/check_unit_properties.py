"""Join guarded Config-N display settings to typed document properties."""
import base64
from collections import Counter
import json
from pathlib import Path
import struct
import sys
from xml.etree import ElementTree

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'EXP207'))
from units import table

FIELDS = (
    ('Linear', 0, 'LinearDecimalPlaces', 'linearDecimalPlaces'),
    ('Linear', 32, 'LinearFractionDenominator', 'linearFractionDenominator'),
    ('Linear', 40, 'LinearFeetAndInchesFormat', 'linearFeetAndInchesFormat'),
    ('Dual', 0, 'DualLinearDecimalPlaces', 'dualLinearDecimalPlaces'),
    ('Dual', 4, 'DualLinearDecimalDisplay', 'dualLinearDecimalDisplay'),
    ('Dual', 32, 'DualLinearFractionDenominator', 'dualLinearFractionDenominator'),
    ('Dual', 40, 'DualLinearFeetAndInchesFormat', 'dualLinearFeetAndInchesFormat'),
    ('Angular', 0, 'AngularDecimalPlaces', 'angularDecimalPlaces'),
    ('Time', 0, 'TimeDecimalPlaces', 'timeDecimalPlaces'),
)


def read_props(xml):
    if not xml or not xml.lstrip().startswith('<'):
        return {}
    try:
        values = {}
        for x in ElementTree.fromstring(xml).iter():
            key = x.get('name', '')
            if not key.startswith('SW_Units') or len(x) != 1 or not x[0].tag.endswith('}i4'):
                continue
            val = int(x[0].text)
            if key in values:
                return {}
            values[key] = val
        return values
    except (ElementTree.ParseError, ValueError):
        return {}


def decode(r, scope):
    cfg, i, p, encoded = scope
    b = base64.b64decode(encoded)
    try:
        a, _, _, width, _, tags, slots = table(b, r['code'])
    except (AssertionError, ValueError, IndexError, struct.error):
        return None
    if a != 0 or width != 62:
        return None
    ls = [aa for aa, _, _, name in slots if name == 'length' and aa < tags[1][0]]
    ang = [aa for aa, _, _, name in slots if name == 'moAngleUserUnits_c']
    time = [aa for aa, _, _, name in slots if name == 'moTimeUnits_c']
    if len(ls) < 2 or len(ang) != 1 or len(time) != 1:
        return None
    return cfg, i, p, b, dict(Linear=ls[0], Dual=ls[1], Angular=ang[0], Time=time[0])


rows = []
counts = Counter()
sibling_counts = Counter()
for ln in sys.stdin:
    r = json.loads(ln)
    counts['parts'] += 1
    vals = read_props(r['d'])
    key = 'SW_Units'
    if not all(key+field in vals for _, _, field, _ in FIELDS):
        continue
    if len(r['active']) != 1 or r['cfg'] != r['active'][0]:
        counts['activeNotIndependentlyBound'] += 1
        continue
    count_sibling = False
    for s in r['scopes']:
        if (rec := decode(r, s)) is None:
            continue
        cfg, i, p, b, bases = rec
        tests = []
        for role, rel, field, label in FIELDS:
            want = vals[key+field]
            pos = bases[role] + rel
            got = b[pos]
            shifts = [b[pos+d]==want for d in (-4,-2,2,4)]
            word = int.from_bytes(b[pos:pos+4], 'little') == want
            tests.append([label, p+pos, want, got, shifts, word])
        if cfg != r['cfg']:
            count_sibling = True
            sibling_counts['all'] += 1
            sibling_counts['tupleMatches'] += all(v[2]==v[3] for v in tests)
            sibling_counts['hasDisagreement'] += any(v[2]!=v[3] for v in tests)
            continue
        counts['active'] += 1
        rows.append([r['h'], r['code'], cfg, i, tests])
    counts['partsWithReadableSibling'] += count_sibling
rows.sort()
fields = {}
for _, _, _, _, items in rows:
    for label, _, want, got, shifts, word in items:
        q = fields.setdefault(label, dict(compared=0, exact=0, exactLE32=0,
                                         shifted=[0]*4, shiftedNonzero=[0]*4,
                                         histogram=Counter()))
        q['compared'] += 1
        q['exact'] += want == got
        q['exactLE32'] += word
        q['histogram'][want] += 1
        for j, v in enumerate(shifts):
            q['shifted'][j] += v
            q['shiftedNonzero'][j] += v and want != 0
print(json.dumps(dict(counts=counts, sibling=sibling_counts, fields=fields, rows=rows),
                 sort_keys=True, separators=(',', ':')))
