"""EXP-865. Read the six declared encoder trims and the two compact references."""
from pathlib import Path
import re
import json
import struct
import sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{k}') for k in (837,790)]
from read_versioned_split_selections import inputs,candidates,features_tag
from verify_template_radii import read_parameter

KEY='31596c7e7761cadeb36737b91a857597d5a5c686c49b7faee9ed2fb1aef29868'
N=bytes.fromhex('7dc39425ad49b254')*2


def triples(b,a):
    return struct.unpack_from('<3I',b,a)


def main(root,maps):
    f,=[v for v in inputs(root,maps) if v['sha']==KEY]
    assert f['version']==16000
    s=f['streams'][9];b=s['data']
    assert (85126,85164,91,'Chanfrein1') in list(candidates(b,features_tag(b)))
    assert struct.unpack_from('<H',b,85585)==(6,)
    assert struct.unpack_from('<H',b,86597)==(2,)
    h=[]
    intervals=[]
    def mark(a,z,k):
        intervals.append([KEY[:8],s['id'],a,z,'chamferRecordSubset.'+k])
    for k in range(1,7):
        d=85453+20*k
        assert b[d-8:d]==bytes.fromhex('3480030636803900')
        assert triples(b,d)==(91,0x6973dbbb,k)
        a=85587+168*(k-1)
        assert b[a:a+18]==bytes.fromhex('058201000000000000000400000000020000')
        assert b[a+22:a+38]==N
        rows=[]
        for j in range(4):
            p=a+40+28*j
            tag,ctx,R,C=struct.unpack_from('<4H',b,p)
            assert tag in (0x824f,0x8252) and (ctx,R,C)==(0,0x8036,57)
            rows.append([p+8,tag,*triples(b,p+8)])
            mark(p+8,p+20,'supportName')
        mark(d,d+12,'declaredResultName')
        h.append(dict(slot=k,resultAt=d,wrapper=a,names=rows))
    records=[]
    for j in range(2):
        a=86599+148*j
        assert struct.unpack_from('<II',b,a+11)==(104,104)
        word,=struct.unpack_from('<H',b,a+84)
        assert word==1602-9*j and b[a+86:a+88]==bytes(2)
        records.append([a,word])
        mark(a+84,a+86,'localSelectedWrapper')
    p,r=read_parameter(b,87574,'D1')
    q,angle=read_parameter(b,89371,'D2')
    assert (p,r,q,angle)==(87606,.0005,89403,.78539816339745)
    print(json.dumps(dict(file=KEY,stream=s['id'],distance=r,angle=angle,owner=91,stamp=0x6973dbbb,atom=104,
                          wrappers=h,words=records,fields=intervals),separators=(',',':')))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
