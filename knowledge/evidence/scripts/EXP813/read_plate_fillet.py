"""EXP-813. Read the two long-side and 28 hole selections of the last fillet."""
import json
import lzma
import struct
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / f'EXP{i}') for i in (183, 192, 203, 213, 486, 790, 805)]
from arrays import arrays
from feature_nodes import candidates, features_tag, inputs, xml
from regions import group, slots
from read_fillet_selection import EDGE, KEY
from verify_template_radii import read_parameter
from virtual import recover


def u16(b, p):
    return struct.unpack_from('<H', b, p)[0]


def u32(b, p):
    return struct.unpack_from('<I', b, p)[0]


def name(b, p):
    if u16(b,p) != 0x834d or b[p+2:p+14] != EDGE or b[p+22:p+38] != KEY:
        return None
    O = (44, 68, 88, 108)
    if any(b[p+i:p+i+4] != bytes.fromhex('4b824e02') or u32(b,p+i+4) != 39 for i in O):
        return None
    return p, u32(b,p+18), *(u32(b,p+i+12) for i in O)


def component(b, p, width, code):
    if b[p:p+11] != bytes.fromhex('4a832d8002000000000000') or u32(b,p+11) != 122:
        return None
    if b[p+47:p+63] != b'\xff'*16 or b[p+63:p+83] != bytes(20):
        return None
    if u32(b,p+83) != code or b[p+87]:
        return None
    t = u16(b,p+88)
    m = name(b,p+88) if width==290 else None
    if width==290 and m is None or width==152 and (not 0<t<0x7fff or b[p+90:p+152]!=bytes(62)):
        return None
    return m if width==290 else t


def main(root,maps,prior,dest):
    old = json.loads(prior.read_text())
    geo = json.loads(subprocess.check_output([sys.executable,str(BASE/'EXP812'/'read_stop_fillet.py'),
                                               str(root),str(maps),str(prior),'-']))
    f = next(f for f in inputs(root,maps) if f['sha']==old['part'])
    s = next(v for v in f['streams'] if v['id']==old['stream'])
    b,c = s['data'],f['version']
    key = next(v for v in f['streams'] if v['type'] in ('KeyWords','KeyWords__ZLB'))
    K = {(int(x.get('id')),x.get('Name')):x.get('Type') for x in xml(key) if x.get('id') and x.get('Name')}
    E = [(p,j) for p,_,j,n in candidates(b,features_tag(b)) if K.get((j,n))=='Fillet']
    assert E == [(225379,472),(364964,477)] and c==18000
    start=E[-1][0]
    short = u16(b,start-2)
    assert 0x8000<=short<0xffff
    h=365879
    selected=[]
    for i in range(30):
        p=h+140*i
        q=name(b,p)
        assert q is not None and not any(name(b,p+k) for k in (-2,2))
        selected.append(q)
    assert len({q[1] for q in selected})==30
    L=h+30*140+6
    assert L==370085 and (u16(b,L),u16(b,L+2))==(0x8055,30)
    p=L+4
    expansions=[]
    refs=[]
    for i in range(30):
        w=290 if i<2 else 152
        q=component(b,p,w,c)
        assert q is not None and not any(component(b,p+d,w,c) is not None for d in (-2,2))
        if w==290:
            prior0,=[t for t in selected if b[t[0]:t[0]+140]==b[p+88:p+228]]
            expansions.append([p,prior0[0],*q[2:]])
        else:
            refs.append([p,q])
        p+=w
    assert p==374925 and all(refs[i][1]-refs[i-1][1]==-9 for i in range(1,len(refs)))
    assert [x[1] for x in expansions]==[h+140,h]
    assert all(a[2]==0 and a[3]==a[4]==a[5] for a in selected[2:])
    name_keys={a[3] for a in selected[2:]}
    assert len(name_keys)==28 and all(a[2]==1 for a in selected[:2])
    A=list(arrays(b,c))
    V,_=recover(b,c,A)
    G,=[x for x in A+[r[0] for r in V] if 5576<x[0]<x[1]<44359]
    _,reg,_,_=group(b,old['regionRange'][0],c)
    slots0=slots(b,G)
    pids, sidset={},set()
    for i,label,coords,_ in old['caseRows']:
        R=reg[i][3]
        if label=='circle':
            j,=[v[-1] for v in R]
            kp,ks,*_=slots0['arc'][j]
            pids[i]=kp
            sidset.add(ks)
        else:
            line_keys=[]
            for a0,b0 in zip(coords,coords[1:]+coords[:1]):
                J=[r[-1] for r in R]
                (kk,)=[j for j in J if {G[2][i0][3]+2 for i0 in struct.unpack_from('<HH',b,G[3][j][3])}=={a0,b0}]
                line_keys.append(slots0['line'][kk][0])
    assert len(pids)==28 and set(pids.values())==name_keys
    assert len(sidset)==28 and sidset!=name_keys
    assert len(line_keys)==4 and set(line_keys)=={33,34,35,36}
    out=[]
    for p,q,cap,k,u,v in expansions:
        i=line_keys.index(k)
        assert cap==1 and {u,v}=={line_keys[i-1],line_keys[(i+1)%4]}
        out.append([p,k,i])
    assert len(out)==2 and (out[0][2]-out[1][2])%4==2
    D1=375638
    assert b[D1-2:D1+8].endswith(bytes.fromhex('fffeff0244003100'))
    scalar,r=read_parameter(b,D1-2,'D1')
    assert scalar==375668 and r==0.002
    centre=scalar+32
    assert b[centre:centre+24]==b[centre+24:centre+48]
    C=struct.unpack_from('<3d',b,centre)
    geo.update(plateRadius=r,plateMeasure=C,selectedSides=out,plateCircleOrder=list(pids.values()))
    fields=[]
    def add(a,z,k):
        fields.append([f['sha'][:8],s['id'],a,z,'plateFillet.'+k])
    add(start-2,start,'reusedClassTag')
    for a in selected:
        p=a[0]
        add(p,p+2,'edgeShortTag')
        add(p+2,p+18,'edgePrefixUnknown')
        add(p+18,p+22,'edgeWordUnknown')
        add(p+22,p+38,'edgeMarker')
        for i,k in zip((44,68,88,108),('capLevelKey','sourceSideP','neighbourOrArcP','otherNeighbourOrArcP')):
            add(p+i,p+i+2,'featureNameShortTag')
            add(p+i+2,p+i+4,'documentWordUnknown')
            add(p+i+4,p+i+8,'sourceFeatureId')
            add(p+i+8,p+i+12,'sourceTokenUnknown')
            add(p+i+12,p+i+16,k)
    add(L,L+2,'listShortTag')
    add(L+2,L+4,'inputCount')
    for p,_ in refs:
        for a,z,k in [(0,2,'edgeComponentShortTag'),(2,4,'componentShortTag'),
                      (4,11,'componentLeadUnknown'),(11,15,'bodyAtom'),
                      (15,47,'componentWordsUnknown'),(47,63,'componentSentinel'),
                      (63,83,'preReleaseWordsUnknown'),(83,87,'copiedSaveCode'),
                      (87,88,'referenceLeadUnknown'),(88,90,'localEdgeReference'),
                      (90,152,'componentTrailerUnknown')]:
            add(p+a,p+z,k)
    for a,*_ in expansions:
        add(a+11,a+15,'bodyAtom')
        for off,k in zip((144,168,188,208),('capLevelKey','sourceSideP','neighbourOrArcP','otherNeighbourOrArcP')):
            add(a+off,a+off+4,k)
    add(centre,centre+24,'measurementCentreMetres')
    add(centre+24,centre+48,'measurementCentreCopyMetres')
    proof=dict(file=f['sha'],stream=s['id'],save=c,feature=477,inputNameList=[h,h+4200],
               selectionList=[L,374925],copyRows=expansions,referenceRows=refs,
               reusedClass=[start-2,short],earlierNames=selected,
               selectedSides=out,activeLineKeys=line_keys,circleKeys=sorted(name_keys),
               shiftedStarts=0,otherCircleKeysMatched=len(sidset&name_keys),radius=[scalar,r],
               centre=[centre,centre+24],fields=fields)
    if str(dest)=='-':
        print(json.dumps(geo,separators=(',',':')))
    else:
        dest.write_bytes(lzma.compress((json.dumps(proof,sort_keys=True,separators=(',',':'))+'\n').encode()))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
