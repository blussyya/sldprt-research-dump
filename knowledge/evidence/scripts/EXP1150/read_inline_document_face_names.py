"""Read a face name after its inline document, without a native width witness."""
from collections import Counter
import json
from pathlib import Path
import re
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{n}')for n in (183,203,330)]
from arrays import inputs
from external_document_spans import EXTERNAL,declaration,read,simple_name
from feature_nodes import xml

FR=declaration('moFR_c')
LITERAL=re.compile(rb'\xff\xff\x01\x00(..)([A-Za-z_][A-Za-z_0-9]{3,64}_c)',re.S)
FORMS={'moFromSktEnt3IntSurfIdRep_c','moEndFace3IntSurfIdRep_c','moFromSktEntSurfIdRep_c',
       'moEndFaceSurfIdRep_c','moFilletSurfIdRep_c','moSimpleSurfIdRep_c','moSurfaceIdRep_c'}
ERRORS=(AssertionError,IndexError,UnicodeError,ValueError,struct.error)


def main(root,maps,controls=False):
    C=Counter()
    O=[]
    seen=set()
    for f in inputs(root,maps):
        h,code=f['sha'],f['version']
        if h in seen:
            continue
        seen.add(h)
        K=next((s for s in f['streams']if s['type']in ('KeyWords','KeyWords__ZLB')),None)
        if K is None:continue
        ids={int(x.get('id'))for x in xml(K)if x.get('id')}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':continue
            b=s['data']
            for m in LITERAL.finditer(b):
                kind=m[2].decode()
                if kind not in FORMS or struct.unpack('<H',m[1])[0]!=len(m[2]):
                    continue
                q=m.end()
                if not b.startswith(bytes(2)+FR,q):
                    continue
                at=q+2+len(FR)
                t=struct.unpack_from('<H',b,at)[0]
                literal=b.startswith(EXTERNAL,at)
                if not literal and not 0x8000<=t<0xffff:
                    C['otherDocumentTag']+=1;continue
                C['inlineProposed']+=1
                p=at+(len(EXTERNAL)if literal else 2)
                try:
                    handles,st,header,items,z,end,label=read(b,p,code)
                except ERRORS:
                    C['documentVariantOpen']+=1;continue
                C['readDocumentBody']+=1
                if len(st)==2:
                    C['twoHandleStrings']+=1
                    C['matchingHandleBasenames']+=bool(simple_name(st[0])and simple_name(st[0])==simple_name(st[1]))
                zero=struct.unpack_from('<I',b,end+12)[0]==0
                preferred=16 if zero else 12
                opts=[]
                for n in (8,12,16,20,24)if controls else (preferred,):
                    ownerAt=end+n
                    if ownerAt+24>len(b):continue
                    owner,stamp=struct.unpack_from('<II',b,ownerAt)
                    if owner not in ids or not stamp:continue
                    if not controls and not 725846400<=stamp<2145916800:
                        C['savedSecondOutsideBar']+=1;continue
                    keyAt=ownerAt+8
                    words=[list(struct.unpack_from('<3i',b,keyAt+shift))for shift in (-4,-2,0,2,4)]
                    opts.append(n)
                    O.append(dict(file=h,stream=s['id'],code=code,className=kind,at=m.start(),body=q,
                                  frAt=q+2,docAt=at,docLiteral=literal,docBody=p,handles=handles,
                                  inlineStrings=items,docHeader=header,labelStart=z,labelEnd=end,
                                  labelEmpty=not label,featureAt=ownerAt,keyAt=keyAt,tailBytes=n,
                                  preferTail=preferred,owner=owner,stamp=stamp,words=words))
                C['namesAfterDocument']+=bool(opts)
                C['ambiguousOwnerAnchor']+=len(opts)>1
    print(json.dumps(dict(counts=C,rows=sorted(O,key=lambda r:(r['file'],r['stream'],r['at'],r['keyAt']))),indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:3]),controls='--tail-controls' in sys.argv[3:])
