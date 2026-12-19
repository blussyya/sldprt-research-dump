"""Read indexed sketch or curve components after a checked wire contact."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{x}') for x in (183,199,203,474)]
from arrays import inputs
from feature_nodes import candidates, features_tag, xml
from profile_wire_prefix import DIRECT, VERSION_MARK, WIRE, body_width

TAG=struct.Struct('<H')
FEATURE=struct.Struct('<II')
L=re.compile(rb'\xff\xff\x01\x00(..)(mo[A-Za-z_0-9]{3,50}_c)',re.S)
OFFSETS=(-4,-2,0,2,4)


def short(b,a):
    return 0x8000<=TAG.unpack_from(b,a)[0]<0xffff


def component(b,a,c):
    if all(short(b,a+2*j)for j in range(3)) and S.unpack_from(b,a+6)[0]==2:
        return a+6+body_width(c),'threeShortTags'
    if short(b,a):
        literal=L.match(b,a+2)
        if literal and literal[2]==b'moCompReferenceCurve_c' and int.from_bytes(literal[1],'little')==len(literal[2]):
            p=literal.end()
            if short(b,p) and S.unpack_from(b,p+2)[0]==2:
                return p+2+body_width(c),'shortThenReferenceCurve'
    m=re.match(rb'\xff\xff\x01\x00\x13\x00moGeneralCurveRef_w',b[a:a+25])
    if m:
        literal=L.match(b,a+m.end())
        if literal and literal[2]==b'moCompRefCurve_c' and int.from_bytes(literal[1],'little')==len(literal[2]):
            p=literal.end()
            if short(b,p) and S.unpack_from(b,p+2)[0]==2:
                return p+2+body_width(c),'twoLiteralCurveTags'
    return None,None


def main(root,maps,witness):
    keys=defaultdict(list)
    for h,c,i,k,*x in json.loads(witness.read_text())['ranges']:
        if k=='wire':
            keys[h,i].append((c,*x))
    count=Counter(); rows=[]
    for f in inputs(root,maps):
        h=f['sha']
        if not any(k[0]==h for k in keys):
            continue
        K=next((s for s in f['streams']if s['type']in ('KeyWords','KeyWords__ZLB')),None)
        indexed=defaultdict(set)
        for x in xml(K):
            if x.get('Name') and x.get('id') and int(x.get('id'))>0:
                k=x.tag.rsplit('}',1)[-1]
                indexed[int(x.get('id'))].add(k if k!='Feature' else 'Feature')
        for s in f['streams']:
            if not (refs:=keys.pop((h,s['id']),())):
                continue
            b=s['data']
            try:
                N=list(candidates(b,features_tag(b)))
            except (AssertionError,struct.error):
                N=[]
            Ls={m.end():m[2].decode('ascii')for m in L.finditer(b)if int.from_bytes(m[1],'little')==len(m[2])}
            for c,a,p,z,form,child in refs:
                count['checkedWireContacts']+=1
                assert b[a:p]==WIRE
                q,kind=component(b,z,c)
                if q is None:
                    rows.append(dict(file=h[:8],stream=s['id'],code=c,contact=a,childAt=z,form=form,unread=child))
                    continue
                if q+DIRECT[c]+12>len(b):
                    continue
                v=FEATURE.unpack_from(b,q)[0]
                modes=[n for n in (2,3) if b[q+32:q+36+4*n]==VERSION_MARK*n+bytes(4)]
                retained=S.unpack_from(b,q+36+4*modes[0])[0] if len(modes)==1 else None
                u=q+DIRECT[c]
                tests=[delta for delta in OFFSETS if FEATURE.unpack_from(b,q+delta)[0] in indexed]
                lv=[delta for delta in OFFSETS if b[u+delta:u+delta+8]==struct.pack('<d',1)]
                count['checkedCandidates']+=1
                count['matchedIndexedTarget']+=v in indexed
                count['oneMarkerRun']+=len(modes)==1
                count['wordEqualsSavedCode']+=retained==c
                count['uniqueIDAndUnitRead']+=tests==lv==[0]
                rows.append(dict(file=h[:8],stream=s['id'],code=c,contact=a,childAt=z,form=form,
                    kind=kind,targetAt=q,target=v,kinds=sorted(indexed.get(v,())),
                    literalTargetClass=sorted({Ls[x]for x,_,j,_ in N if j==v and x in Ls}),idControls=tests,
                    unitControls=lv,unitAt=u,markers=modes,retainedWord=retained,nextRecordFrom=child))
    assert not keys
    print(json.dumps(dict(counts=count,rows=rows),indent=1,sort_keys=True))

S=struct.Struct('<I')
if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
