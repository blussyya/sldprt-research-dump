"""EXP-858. Read the encoder's two forms of contour names and bounds."""
from pathlib import Path
import json
import struct
import sys

P = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(P / f'EXP{k}') for k in (837, 790)]
from read_versioned_split_selections import broad, candidates, features_tag, inputs
from verify_template_radii import read_parameter

CODE = 16000
PROFILE = '31596c7e7761cadeb36737b91a857597d5a5c686c49b7faee9ed2fb1aef29868'
CONFIG = b'\xff\xfe\xff\x06' + 'Défaut'.encode('utf-16-le')
PAIR = [(46480,47550), (46630,47976), (46780,48402),
        (46930,48828), (47150,49330), (47300,49756)]


def read(f):
    assert f['version'] == CODE
    s = f['streams'][9]
    b = s['data']
    assert s['type'] == 'Config-N-ResolvedFeatures'
    tag = b'\xff\xff\x01\x00\x0e\0moOneContour_c'
    assert b[46458:46478] == tag and struct.unpack_from('<H',b,46478)==(4,)
    assert b[47548:47550] == b'\x04\0' and b[49328:49330] == b'\x02\0'
    assert f['streams'][4]['type'] == 'Config-N' and f['streams'][4]['data'][3822:3838] == CONFIG
    nodes = [(a,n,k) for a,_,k,n in candidates(b,features_tag(b)) if k in (48,57,128,129)]
    assert nodes == [(33944,'Esquisse3',48),(43169,'Boss.-Extru.3',57),
                     (46179,'Boss.-Extru.6',128),(46241,'Esquisse3<4>',129)]
    fields = []
    def mark(a,z,k):
        fields.append([PROFILE[:8],s['id'],a,z,'copiedContour.'+k])
    mark(47548,47550,'edgeCount')
    mark(49328,49330,'edgeCount')
    records, contexts, bias = [], [], 0
    for j,(left,right) in enumerate(PAIR):
        assert b[left:left+40] == b[right:right+40]
        o, rows = [], []
        for h,offset in enumerate((40,62,86,110)):
            a, q = left+offset, right+offset+69*h
            assert b[a:a+6] == b[q:q+6]
            assert b[a+6:a+8] == bytes.fromhex('3900')
            ctx=b[q+6:q+77]
            assert len(ctx)==71 and ctx[:6]==bytes.fromhex('38803b003c00')
            assert ctx[43:59]==CONFIG
            contexts.append(ctx)
            assert b[q+77:q+89] == b[a+8:a+20]
            tag, classe = b[a:a+2].hex(), struct.unpack_from('<H',b,a+4)[0]
            assert classe==0x8036
            source, stamp, key=struct.unpack_from('<3I',b,q+77)
            assert (source,stamp)==(48,0x6973db19)
            assert b[q+79:q+91] != b[a+8:a+20]
            bias += 1
            mark(q,q+6,'nameReferenceHeader')
            mark(q+6,q+49,'unknownNestedContextPrefix')
            mark(q+49,q+65,'nestedConfigurationName')
            mark(q+65,q+77,'unknownNestedContextSuffix')
            mark(q+77,q+89,'sourceSketchStampAndKey')
            o.append([tag,key])
            rows.append(q)
        normalized=bytearray(b[right:right+426])
        for h,offset in reversed(list(enumerate((40,62,86,110)))):
            a=offset+6+69*h
            normalized[a:a+71]=b[left+offset+6:left+offset+8]
        assert bytes(normalized)==b[left:left+150]
        records.append({'short':left,'nested':right,'names':o,'nestedNameOffsets':rows})
    assert len(set(contexts)) == 1
    assert [x['names'][0][1] for x in records] == [0]*6
    boxes=[]
    for a,q,k in ((47088,49262,100000),(47458,50190,100001)):
        assert b[a:a+32]==b[q:q+32]
        assert b[q-6:q-4]==bytes.fromhex('8d81')
        mark(q,q+24,'copiedBoxCentre')
        mark(q+24,q+32,'copiedBoxDiagonal')
        boxes.append([a,q,struct.unpack_from('<4d',b,q),k])
    assert struct.unpack_from('<I',b,49322)==(100000,)
    assert struct.unpack_from('<I',b,50250)==(100001,)
    _,depth=read_parameter(b,52115,'D1')
    assert depth==.015
    mark(52147,52155,'D1Length')
    mark(52178,52202,'referenceStartPoint')
    mark(52202,52226,'referenceEndPoint')
    r,= [r for r in broad(b,CODE) if r[0]==34127]
    pts=[struct.unpack_from('<2d',b,q[3]+2) for q in r[2]]
    L,C=r[3]
    assert len(L)==len(C)==1
    key=lambda q:struct.unpack_from('<I',b,q[1])[0]
    assert (key(L[0]),key(C[0]))==(5,2)
    e=struct.unpack_from('<3H',b,L[0][3])
    assert e==(3,4,1) and pts[3][0]==pts[4][0]
    assert struct.unpack_from('<H',b,C[0][2])[0]==0 and pts[0]==(0.,0.)
    return dict(file=PROFILE, stream=s['id'], boxes=boxes, records=records, bias=bias, fields=fields,
                depth=depth, start=struct.unpack_from('<3d',b,52178),end=struct.unpack_from('<3d',b,52202),
                chord=[pts[3],pts[4]],sourceCentre=pts[0],radiusPoint=pts[1])


if __name__=='__main__':
    root,maps=map(Path,sys.argv[1:])
    cases=[f for f in inputs(root,maps) if f['sha']==PROFILE]
    assert len(cases)==1
    print(json.dumps(read(cases[0]),separators=(',',':')))
