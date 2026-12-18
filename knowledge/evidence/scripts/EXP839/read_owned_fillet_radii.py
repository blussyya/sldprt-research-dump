"""EXP-839. Read the selected edge components and repeated scalar radius."""
from collections import Counter
import json
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP837'))
from read_versioned_split_selections import halves,inputs,tag,features_tag,candidates,xml,read_parameter

RADIUS=tag('ThreeDRadiusDim_c')
ITEM=tag('edgeRadiusObject_c')
DISPLAY=tag('moDisplayRadialDim_c')
EDGE=tag('moCompEdge_c')
CASE={
    '07ff8da1':(12000,8,66,104,0,57079,8,0,58259,58875,0.00175),
    '44afdb7c':(12000,8,38,101,0,11748,12,0,13504,14120,.03),
    '41b71219':(16000,9,165,102,0,97983,20,0,100971,101719,.003),
    '678a73af':(16000,9,1029,211,211,559906,32,8,566004,566752,.01),
}
SENTS=bytes.fromhex('7dc39425ad49b254')*2


def scalar(b,q):
    a=q+len(RADIUS)
    assert struct.unpack_from('<I',b,a)==(1,) and 0x8000<=halves(b,a+4,1)[0]<0xffff
    p,r=read_parameter(b,a+6,'D1')
    E=b[p:p+8]
    assert 1e-8<r<10 and b[p+31:p+55]==b[p+55:p+79]
    for d in (279,513,537):
        assert b[p+d:p+d+8]==E and all(b[p+d+x:p+d+x+8]!=E for x in (-2,2))
    assert b[p+271:p+279]==bytes(8)
    assert struct.unpack_from('<d',b,p+287)==(-1.,)
    assert b[p+497:p+513]==bytes.fromhex('00000000fffeff0000000000ffffffff')
    assert struct.unpack_from('<4I',b,p+521)==(8,16,1,1)
    assert b[p+545:p+549]==bytes.fromhex('fffeff00') and 0x8000<=halves(b,p+549,1)[0]<0xffff
    return p,r


def list_rows(b,c,h,code,stream,owner,atom,second,start,n,inline,r0,p0,radius):
    def mark(a,z,k):
        assert a<z
        F.append([h,stream,a,z,'ownedFillet.'+k])
    F=[]
    width=144 if code==12000 else 148
    first=start-16 if h=='44afdb7c' else start
    outer,count=halves(b,first-4,2)
    assert 0x8000<=outer<0xffff and count==n
    mark(first-4,first-2,'selectionListClass')
    mark(first-2,first,'selectionCount')
    assert b[r0:r0+len(ITEM)]==ITEM and halves(b,r0-4,2)==(outer,1)
    mark(r0-4,r0-2,'radiusListClass')
    mark(r0-2,r0,'radiusCount')
    mark(r0,r0+len(ITEM),'radiusItemClass')
    d=r0+len(ITEM)
    if code==12000:
        assert b[d:d+len(DISPLAY)]==DISPLAY
        mark(d,d+len(DISPLAY),'literalRadialDisplayClass')
    else:
        assert 0x8000<=halves(b,d,1)[0]<0xffff
        mark(d,d+2,'shortRadialDisplayClass')
    t=p0-38-len(RADIUS)
    assert b[t:t+len(RADIUS)]==RADIUS and scalar(b,t)==(p0,radius)
    mark(t,t+len(RADIUS),'typedRadiusClass')
    mark(p0,p0+8,'radiusMetres')
    mark(p0+31,p0+55,'measurementPointUnknown')
    mark(p0+55,p0+79,'repeatedMeasurementPointUnknown')
    for d in (279,513,537):
        mark(p0+d,p0+d+8,'repeatedRadiusMetres')

    j=start
    classWord=None
    R=[]
    refs=[]
    for k in range(n):
        if k==0 and first!=start:
            assert b[first:j+2]==EDGE
            mark(first,j+2,'literalComponentEdgeClass')
        else:
            head,=halves(b,j,1)
            if classWord is None:
                classWord=head
            assert head==classWord and 0x8000<=head<0xffff
            mark(j,j+2,'shortComponentClass')
        u,M=halves(b,j+2,2)
        assert (u,M)==(0x802f if h=='678a73af' else 0x802d,2)
        assert struct.unpack_from('<IBII',b,j+6)==(0,0,atom,second)
        assert b[j+47:j+63]==b'\xff'*16
        assert b[j+19:j+47] in (bytes(28),bytes(16)+b'\x01'+bytes(11))
        mark(j+2,j+4,'unitClass')
        mark(j+4,j+11,'unitPrefixUnknown')
        mark(j+11,j+15,'bodyAtom')
        mark(j+15,j+19,'secondBodyWordUnknown')
        mark(j+19,j+47,'unitFieldsUnknown')
        mark(j+47,j+63,'sentinel')
        end=j+(314 if k<inline else width)
        if k>=inline:
            offset=j+width-64
            L,=halves(b,offset,1)
            assert 0<L<0x8000 and b[offset+2:end]==bytes(62)
            refs.append(L)
            mark(j+63,offset,'componentPrefixUnknown')
            mark(offset,offset+2,'archivedEdgeReference')
            mark(offset+2,end,'componentTailUnknown')
            R.append([j,end,L])
        else:
            assert b[j+84:j+102]==bytes.fromhex('028701000000000000000400000000030000')
            assert b[j+106:j+122]==SENTS
            mark(j+63,j+84,'componentPrefixUnknown')
            mark(j+84,j+86,'inlineEdgeClass')
            mark(j+86,j+106,'inlineEdgeHeadUnknown')
            mark(j+106,j+122,'inlineEdgeSentinel')
            mark(j+122,end,'inlineEdgeTreeUnknown')
            R.append([j,end,None])
        j=end
    assert all(a-b==9 for a,b in zip(refs,refs[1:]))
    assert halves(b,j,2)==(outer,0)
    assert j<r0
    return dict(file=h,save=code,stream=stream,owner=owner,atom=atom,second=second,listStart=first-4,
                listEnd=j,items=R,radius=radius,radiusAt=p0,fields=sorted(F))


def main(root,maps,mode,destination):
    files=set()
    qualified=Counter()
    cases=[]
    for f in inputs(root,maps):
        identity=f['sha']
        if identity in files:
            continue
        files.add(identity)
        d,c=identity[:8],f['version']
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            for m in re.finditer(re.escape(RADIUS),b):
                a=m.start()
                try:scalar(b,a)
                except (AssertionError,IndexError,struct.error,UnicodeError):continue
                qualified[c]+=1
            row=CASE.get(d)
            if not row or s['id']!=row[1]:
                continue
            code,i,owner,atom,secondary,first,n,inline,r0,p0,r=row
            assert c==code
            kw=next(x for x in f['streams'] if x['type'] in ('KeyWords','KeyWords__ZLB'))
            K={(int(x.get('id')),x.get('Name')):x.tag for x in xml(kw) if x.get('id') and x.get('Name')}
            F=max((p,k,name,K[k,name]) for p,_,k,name in candidates(b,features_tag(b)) if p<first and (k,name) in K)
            assert F[1]==owner and F[3]=='Feature'
            D=tag('Fillet_c')
            assert b[F[0]-len(D):F[0]]==D
            cases.append(list_rows(b,c,d,*row))
    assert (len(files),len(cases))==((217,4) if mode=='original' else (1000,0))
    data=dict(files=len(files),qualified=dict(qualified),cases=sorted(cases,key=lambda q:q['file']))
    if str(destination)=='-':
        for q in cases:
            del q['fields']
        print(json.dumps(data,separators=(',',':')))
    else:
        destination.write_text(json.dumps(data,separators=(',',':'),sort_keys=True)+'\n')


if __name__=='__main__':
    root,maps,mode,out=sys.argv[1:]
    main(Path(root),Path(maps),mode,Path(out))
