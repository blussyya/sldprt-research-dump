"""Read literal surface-name prefixes and bounded repeats."""
from pathlib import Path
import json
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'EXP183'))
from arrays import inputs, u16

CLASSES = ('moFilletSurfIdRep_c', 'moMirPatternSurfIdRep_c')


def tag(kind):
    b = kind.encode('ascii')
    return struct.pack('<3H', 0xffff, 1, len(b)) + b


def word(b, at):
    return list(struct.unpack_from('<2H2I', b, at))


def read(root, maps):
    seen = set()
    out = []
    for f in inputs(root, maps):
        if f['sha'] in seen:
            continue
        seen.add(f['sha'])
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b = s['data']
            for kind in CLASSES:
                is_mirror = kind == CLASSES[1]
                for m in re.finditer(re.escape(tag(kind)), b):
                    p = m.end()
                    if p+44 > len(b):
                        continue
                    forms = []
                    for shift in (-4, -2, 0, 2, 4):
                        a = p+shift
                        owner = word(b, a+2)
                        seed = word(b, a+18) if is_mirror else None
                        key_at = a+30 if is_mirror else a+14
                        key = struct.unpack_from('<I', b, key_at)[0]
                        forms.append([shift, owner, seed, key])
                    follow = []
                    if not is_mirror:
                        repeat = u16(b, p+18)
                        for a in range(p+18, len(b)-19, 20):
                            owner = word(b, a+4)
                            if not (0x8000 <= repeat < 0xffff and u16(b, a) == repeat
                                    and b[a+2:a+8] == b[p:p+6] and owner == forms[2][1]):
                                break
                            follow.append([a, struct.unpack_from('<I', b, a+16)[0]])
                    out.append(dict(file=f['sha'], stream=s['id'], code=f['version'], kind=kind,
                                    declaration=m.start(), body=p, shapes=forms, repeats=follow))
    return sorted(out, key=lambda q: (q['file'], q['stream'], q['declaration']))


if __name__ == '__main__':
    print(json.dumps(read(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
