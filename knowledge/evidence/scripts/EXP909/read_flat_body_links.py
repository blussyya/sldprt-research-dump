"""EXP-909. Read the flat-pattern copy of its sheet-body atom."""
from pathlib import Path
import collections
import json
import struct
import sys

P = Path(__file__).resolve().parents[1]
for n in (183, 192, 195, 906, 859):
    sys.path.insert(0, str(P / f'EXP{n}'))
from parameters import candidates, features_tag, inputs
from read_sheet_body_lists import read as read_lists
from read_flat_box_rectangles import read as read_boxes

NAME = b'moFlatPattern_c'
CLASS = struct.pack('<3H', 0xffff, 1, len(NAME)) + NAME
NAMES = {
    ('Flat-Pattern','Bend-Lines','Bounding-Box'),
    ('Etat déplié','Lignes de pliage','Cube de visualisation'),
    ('Развертка','Сгиб-Линии','Граничная рамка'),
}


def read(root, maps):
    tables = collections.defaultdict(list)
    for r in read_lists(root, maps)['lists']:
        tables[r['file']].append(r)
    output = []
    for f in inputs(root, maps):
        for r in tables.pop(f['sha'], []):
            s = f['streams'][r['stream']]
            b = s['data']
            feature = list(candidates(b, features_tag(b)))
            boxes = read_boxes(f, s, collections.Counter()) if f['version'] in (12000,14000,18000) else []
            short = set()
            rows = []
            for j, q in enumerate(r['rows']):
                end = r['rows'][j+1]['header'] if j+1 < r['count'] else len(b)
                i = next(i for i,x in enumerate(feature) if x[0] > q['feature'])
                flat, bends, bbox = feature[i:i+3]
                assert tuple(x[3].rstrip('0123456789') for x in (flat,bends,bbox)) in NAMES
                at = flat[0]
                assert bbox[0] < end and (flat[2]-2,flat[2]-1) == (bends[2],bbox[2])
                assert b[bends[0]-2:bends[0]] == b[bbox[0]-2:bbox[0]]
                if j == 0:
                    lead = at-len(CLASS)
                    assert b[lead:at] == CLASS
                else:
                    lead = at-2
                    tag, = struct.unpack_from('<H', b, lead)
                    assert 0x8000 <= tag < 0xffff
                    short.add(tag)
                shift = 8 if f['version'] == 7000 else 12
                a = lead-shift
                atom, = struct.unpack_from('<I',b,a)
                assert atom == q['atom']
                wrong = [struct.unpack_from('<I',b,a+k)[0] for k in (-2,2)]
                wrong_layout, = struct.unpack_from('<I',b,lead-(20-shift))
                bounds = [v['a'] for v in boxes if bbox[1] <= v['a'] < end and v['owner']==bbox[2]]
                assert len(bounds)<=1
                rows.append(dict(atom=atom,atomAt=a,wordBytesBeforeClass=shift,modifier=q['owner'],
                                 tableFeature=q['feature'],flatFeature=flat[2],flatAt=at,
                                 classAt=lead,bendSketch=bends[2],bendAt=bends[0],boxSketch=bbox[2],
                                 boxAt=bbox[0],rectangleAt=bounds[0] if bounds else None,
                                 wrongWordOffsets=wrong,wrongVersionLayout=wrong_layout))
            assert len(short)==1
            assert sorted(x['rectangleAt'] for x in rows if x['rectangleAt'])==sorted(x['a'] for x in boxes)
            output.append(dict(file=r['file'],save=r['save'],stream=r['stream'],flatPatternShortClass=short.pop(),rows=rows))
    assert not tables
    return sorted(output,key=lambda r:(r['file'],r['stream']))


if __name__=='__main__':
    print(json.dumps(read(*map(Path,sys.argv[1:])),indent=2))
