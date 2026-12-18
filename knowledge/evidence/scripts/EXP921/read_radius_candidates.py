"""EXP-921. Select independently named constant and variable legacy fillet values."""
from pathlib import Path
import bisect
import json
import lzma
import re
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/'EXP195'))
from parameters import inputs, candidates, features_tag, keyword


def read(root, maps, measurements, source):
    by_stream = {}
    for q in json.loads(lzma.decompress(measurements.read_bytes()))['positiveLongPrefix']:
        if source == 'original' and q['file'].startswith('0739c559') or (
                source == 'independent' and q['name'] == 'D1'):
            by_stream.setdefault((q['file'], q['stream']), []).append(q)
    digests = {h for h, _ in by_stream}
    out = []
    for f in inputs(root, maps):
        h = f['sha']
        if h not in digests:
            continue
        labels = {}
        for s in f['streams']:
            if s['type'].startswith('KeyWords'):
                _, words = keyword(s)
                labels.update(words)
        for s in f['streams']:
            selected = by_stream.get((h, s['id']))
            if not selected:
                continue
            b = s['data']
            features = list(candidates(b, features_tag(b)))
            starts = [row[0] for row in features]
            for q in selected:
                i = bisect.bisect_right(starts, q['record']) - 1
                _, _, ident, name = features[i]
                assert ident == q['owner']
                match = re.fullmatch(r'(VarFillet|Fillet)\d+', name, re.I)
                if not match:
                    continue
                tag = match[1].lower()
                vals = labels[q['name']+'@'+name]
                if tag == 'fillet' and not (q['name']=='D1' and len(vals)==1 and next(iter(vals)).startswith('R')):
                    continue
                value = struct.unpack_from('<d', b, q['valueAt'])[0]
                out.append(dict(q, family=tag, value=value))
    expectation = (29, 1) if source == 'original' else (149, 149)
    assert (len(out), len({q['file'] for q in out})) == expectation
    return sorted(out, key=lambda q:(q['file'], q['stream'], q['record']))


if __name__=='__main__':
    root, maps, measurements, source = sys.argv[1:]
    assert source in ('original', 'independent')
    print(json.dumps(read(Path(root), Path(maps), Path(measurements), source)))
