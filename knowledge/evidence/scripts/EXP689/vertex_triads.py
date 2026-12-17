"""Find vertex naming triads from the complete checked byte shape."""
from collections import Counter
from pathlib import Path
import json
import re
import struct
import sys

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 203, 302, 312)]
from feature_nodes import inputs
from vertex_wrapper_spans import VERTEX, prefix

ROW = struct.Struct('<HHHHiII')
NAME = bytes.fromhex('fffeff06') + 'Vertex'.encode('utf-16le')


def layout(b, at, code, long_at):
    start = at
    rows = []
    for j in range(3):
        a, ctx, link, ref, ident, stamp, word = ROW.unpack_from(b, at)
        if not (0x8000 <= a < 0xffff and not ctx and 0x8000 <= link < 0xffff
                and 0 < ref < 0x7fff and 0 < ident < 1000000 and 700000000 <= stamp <= 2000000000):
            return
        rows.append([a, link, ref, ident, stamp, word, j == long_at])
        at += 20
        if j == long_at:
            if b[at:at+4] != bytes(4):
                return
            at += 4
    if at-start != 64 or rows[0][1:5] != rows[1][1:5] or rows[0][1:5] != rows[2][1:5]:
        return
    short = [r[0] for r in rows if not r[6]]
    long = rows[long_at][0]
    if short[0] != short[1] or short[0] == long:
        return
    if [z[-2] for z in rows] not in ([0,1,2], [0,2,3], [3,2,1]):
        return
    width = {9000:16,10000:20,11000:20}[code]
    if b[at:at+width] != bytes(width):
        return
    tail = at + width
    if (b[tail:tail+2] != bytes(2) or struct.unpack_from('<ii',b,tail+18) != (-12345,-12345)
            or struct.unpack_from('<I',b,tail+30)[0] != 9000 or not b.startswith(NAME,tail+52)):
        return
    return long_at, tuple(x[-2] for x in rows), [start,at,tail,tail+52+len(NAME)]


def main(root, maps):
    c=Counter()
    seen=[]
    for f in inputs(Path(root),Path(maps)):
        d,code=f['sha'],f['version']
        if code not in (9000,10000,11000):
            continue
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b=s['data']
            for hit in re.finditer(re.escape(VERTEX),b):
                at=hit.end()
                if not prefix(b,at) or at+200>len(b):
                    continue
                c[f'vertices.{code}']+=1
                for pos in range(3):
                    result=layout(b,at+38,code,pos)
                    if result:
                        c[f'form.{code}.{pos}']+=1
                        seen.append([d[:8],s['id'],code,at,*result])
    print(json.dumps(dict(counts=c,rows=sorted(seen)),indent=2,sort_keys=True))

if __name__=='__main__':
    main(*sys.argv[1:])
