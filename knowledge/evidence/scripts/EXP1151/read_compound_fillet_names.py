"""Read compound fillet children before the first counted edge."""
import json
from pathlib import Path
import re
import struct
import sys

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 330, 1142)]
from arrays import inputs
from external_document_spans import declaration
from read_first_named_chamfer_group import MARK

PARENT = declaration('moSurfaceIdRep_c')
FILLET = declaration('moFilletSurfIdRep_c')
EDGE = declaration('moEdgeRef_c')
PREFIX = struct.Struct('<3H2I')
SHIFTS = (-4, -2, 0, 2, 4)


def read(b, at):
    p = at + len(PARENT)
    child = p + PREFIX.size
    if not b.startswith(FILLET, child):
        return
    q = child + len(FILLET)
    if q + PREFIX.size + 4 > len(b):
        return
    prefix = b[p:child]
    ctx, fr, doc, owner, stamp = PREFIX.unpack(prefix)
    if not (0 < ctx < 0x7fff and 0x8000 <= fr < 0xffff and 0 < doc < 0x7fff):
        return
    if prefix != b[q:q+PREFIX.size]:
        return
    children = [(child, q + PREFIX.size, None)]
    p = q + PREFIX.size + 4
    short = None
    while p + 20 <= len(b):
        tag = struct.unpack_from('<H', b, p)[0]
        if not 0x8000 <= tag < 0xffff or b[p+2:p+16] != prefix:
            break
        if short is not None and tag != short:
            return
        short = tag
        children.append((p, p + 16, short))
        p += 20
    if p + 4 > len(b):
        return
    edge = p + 2
    count, tag = struct.unpack_from('<HH', b, p)
    literal_edge = b.startswith(EDGE, edge)
    if not literal_edge and not 0x8000 <= tag < 0xffff:
        return
    marker = edge + (len(EDGE) if literal_edge else 2) + 20
    if count != len(children) or not MARK.match(b, marker):
        return
    return dict(parent=at, owner=owner, stamp=stamp, context=ctx, fr=fr, doc=doc, children=children,
                countAt=p, count=count, firstMarkerAt=marker, firstEdgeLiteral=literal_edge)


def main(root, maps):
    groups = []
    rows = []
    for f in inputs(root, maps):
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b = s['data']
            for m in re.finditer(re.escape(PARENT), b):
                g = read(b, m.start())
                if g is None:
                    continue
                scope = dict(file=f['sha'], stream=s['id'], code=f['version'])
                groups.append(dict(**scope, **g))
                for a, key_at, short in g['children']:
                    words = [struct.unpack_from('<i', b, key_at + x) for x in SHIFTS]
                    rows.append(dict(**scope, className='moFilletSurfIdRep_c', at=a, body=key_at-14,
                                     parent=g['parent'], keyAt=key_at, owner=g['owner'], stamp=g['stamp'],
                                     doc=g['doc'], fr=g['fr'], contextReference=g['context'],
                                     shortClass=short, words=words))
    return dict(groups=sorted(groups, key=lambda g: (g['file'], g['stream'], g['parent'])),
                rows=sorted(rows, key=lambda r: (r['file'], r['stream'], r['at'])))


if __name__ == '__main__':
    print(json.dumps(main(*map(Path, sys.argv[1:])), indent=1))
