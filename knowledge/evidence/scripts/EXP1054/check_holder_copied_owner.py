"""Check copied holder document and owner fields against separate indexes."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP1047'))
from check_holder_groups import original, net, word
sys.path.insert(0, str(BASE / 'EXP222'))
from equations import string

WIDE = b'\xff\xfe\xff'
OWNER = {12000: 37, 13000: 37, 14000: 38, 15000: 38, 17000: 52}


def check(fixtures, evidence):
    expected = {(r['file'], r['stream']): r for r in evidence['records']}
    counts = Counter()
    by_code = defaultdict(Counter)
    records = []
    for h, c, i, a, b, keys in fixtures:
        r = expected.pop((h, i), None)
        if not r:
            continue
        root, = [id_ for id_, t, _ in keys if t == 'Keywords']
        owner = None
        for group in r['rows']:
            if group['owner'] is not None:
                owner = group['owner']
            assert owner is not None
            for slot in group['slots']:
                w = by_code[c]
                p = slot['featureAt'] + 4
                t1, zero, t2, t3, s1, s2, two, flag, doc = struct.unpack_from('<7HBI', b, p)
                assert zero == flag == 0 and two == 2
                assert doc == root
                assert (t3, s1, s2) == (t2 + 2, t3 + 3 - 0x8000, t3 + 4 - 0x8000)
                q = p + 19
                strings = []
                for _ in range(2 if c == 12000 else 3):
                    assert b.startswith(WIDE, q)
                    z, value = string(b, q)
                    assert not value
                    strings.append([a + q, a + z])
                    q = z
                assert not b.startswith(WIDE, q)
                owner_at = q + (53 if slot['type'] == 'instance' else OWNER[c])
                assert word(b, owner_at) == owner
                w['slots'] += 1
                w['documentRootExact'] += 1
                w['ownerIdExact'] += 1
                w['instance'] += slot['type'] == 'instance'
                w['laterTagStepException'] += t2 != t1 + 2
                w['emptyCStrings'] += len(strings)
                for shift in (-2, 2):
                    w['shiftedRootEqual'] += word(b, p + 15 + shift) == root
                    w['shiftedOwnerEqual'] += word(b, owner_at + shift) == owner
                after = [a + v for v in range(owner_at + 4, min(len(b) - 3, q + 140))
                         if word(b, v) == owner]
                w['holdersWithAnotherOwnerWordInWindow'] += bool(after)
                records.append(dict(file=h, code=c, stream=i, type=slot['type'], child=slot['feature'],
                                    owner=owner, words=[a + p, a + p + 15], stampAt=a + p + 15,
                                    strings=strings, ownerAt=a + owner_at, nextTagDelta=t2 - t1,
                                    laterOwnerCandidates=after))
    assert not expected
    for w in by_code.values():
        counts.update(w)
    return dict(counts=counts, bySaveCode=by_code,
                records=sorted(records, key=lambda r: (r['file'], r['stream'], r['stampAt'])))


if __name__ == '__main__':
    source = json.loads((BASE / 'EXP1047' / 'checked.json').read_bytes())
    with open(sys.argv[3]) as spans, open(sys.argv[4]) as index:
        result = dict(original=check(original(*map(Path, sys.argv[1:3])), source['original']),
                      net=check(net(spans, index), source['net']))
    print(json.dumps(result, sort_keys=True, indent=1))
