import json
import lzma
import sys

def key(f):
    return (f["h"],f["code"],f["config"],f["stream"],f["frame"],f["expandedDigest"])

with lzma.open(sys.argv[1]) as src:
    old=json.load(src)
expected={}
for f in old:
    for n,a,b,nk,nv,dm,d,periodic,closed,rational,codes,_ in f["associations"]:
        if d==1:
            assert len(codes)==3
            k=(*key(f),n,a,b)
            assert k not in expected
            expected[k]=(*codes[2],nv,dm,closed,rational)
with open(sys.argv[2]) as src:
    new=json.load(src)
for r in new["rows"]:
    assert expected.pop(tuple(r[:9]))==tuple(r[9:15])
assert not expected
