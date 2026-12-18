"""EXP-831. Tie six counted edge lists to their named features and body atoms."""
import json
import re
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (183,203,790)]
from feature_nodes import candidates,features_tag,inputs,xml
from verify_template_radii import read_parameter

SHA='4803f393c2928c7ea77815e6bda2b3feb954190fb1f4b2448858d1b890ce6101'
TAGS=bytes.fromhex('7f81')
COMP=bytes.fromhex('ee832d800200')
EDGE=bytes.fromhex('f183010000000000000004000000')
SENTINELS=bytes.fromhex('7dc39425ad49b2547dc39425ad49b254')
FR=bytes.fromhex('42804500')
CASES={
    126:(4,107,0,[(151261,'D1',.011)]),
    1589:(4,205,132,[(483784,'D1',.0004),(485520,'D2',.78539816339745)]),
    822:(4,154,154,[(820573,'D1',.004),(822309,'D2',.78539816339745)]),
    751:(1,149,0,[(847872,'D1',.002)]),
    1744:(7,175,166,[(1371461,'D1',.0012),(1373199,'D3',.0016)]),
    1592:(3,177,177,[(1465384,'D1',.0038),(1467120,'D2',.78539816339745)])}


def component(b,p):
    if not (0<=p<=len(b)-148) or b[p:p+6]!=COMP:
        return None
    if b[p+10] or b[p+19:p+47]!=bytes(28) or b[p+47:p+63]!=b'\xff'*16:
        return None
    if b[p+63:p+84]!=bytes(21) or b[p+86:p+148]!=bytes(62):
        return None
    flags,_,atom,second,=struct.unpack_from('<IBII',b,p+6)
    key=struct.unpack_from('<H',b,p+84)[0]
    if flags not in (0,0x400000) or not 0<key<0x7fff:
        return None
    return flags,atom,second,key


def main(root,maps,classes,dest):
    C,=(q for q in json.loads(classes.read_text())['rows'] if q[0]==SHA[:8])
    assert C[1]=='Contents/Config-0' and dict(C[8])=={
        0x2d:'moUnitComponent_c',0x40:'moFromSktEnt3IntSurfIdRep_c',0x42:'moFR_c',
        0x49:'moEndFace3IntSurfIdRep_c'}
    assert any(q[0]==69 and q[3]=='Défaut' and q[-2:] == [True,True] for q in C[7])
    f=next(x for x in inputs(root,maps) if x['sha']==SHA)
    s,= [q for q in f['streams'] if q['id']==9]
    c,b=f['version'],s['data']
    assert c==16000 and s['type']=='Config-N-ResolvedFeatures'
    kw=next(q for q in f['streams'] if q['type'] in ('KeyWords','KeyWords__ZLB'))
    names={(int(x.get('id')),x.get('Name')):x.tag for x in xml(kw) if x.get('id') and x.get('Name')}
    F=[(p,i,names[i,k]) for p,z,i,k in candidates(b,features_tag(b)) if (i,k) in names]
    featureIds={i for _,i,_ in F}
    picked={}
    fields=[]
    def add(a,z,k):
        fields.append([SHA[:8],9,a,z,'compactEdgeSelection.'+k])

    for q in re.finditer(re.escape(TAGS),b):
        a=q.start()
        n=struct.unpack_from('<H',b,a+2)[0]
        z=a+4+n*148
        if not 1<=n<500 or b[z:z+2]!=TAGS:
            continue
        offsets=list(range(a+4,z,148))
        rows=[component(b,p) for p in offsets]
        if None in rows:
            continue
        i=max(k for k,t in enumerate(F) if t[0]<a)
        start,owner,kind=F[i]
        assert owner not in picked and kind=='Feature'
        N,atom,second,dimensions=CASES[owner]
        assert n==N and {(u,v) for _,u,v,_ in rows}=={(atom,second)}
        assert all(component(b,p+shift) is None for p in offsets for shift in (-2,2))
        assert all(read_parameter(b,p-32,name)==(p,x) for p,name,x in dimensions)
        heads=[start+m.start()-22 for m in re.finditer(re.escape(SENTINELS),b[start:a])
               if b[start+m.start()-22:start+m.start()-8]==EDGE]
        assert len(heads)==n
        keys=[k for _,_,_,k in rows][::-1]
        named=[]
        for j,(p,end) in enumerate(zip(heads,heads[1:]+[a])):
            assert b[p+14:p+18]==bytes.fromhex('00020000') and b[p+22:p+38]==SENTINELS
            add(p,p+2,'namedWrapperTag')
            add(p+2,p+18,'namedWrapperHeadUnknown')
            add(p+18,p+22,'namingEdgeWordUnknown')
            add(p+22,p+38,'namedSentinels')
            slots=[]
            for m in re.finditer(re.escape(FR),b[p:end]):
                f0=p+m.start()-4
                t,ctx,ft,doc,fid,extra=struct.unpack_from('<4H2I',b,f0)
                if not (t&0x8000 and ctx==0 and fid in featureIds):
                    continue
                assert ft==0x8042 and doc==69
                slots.append([f0,t,fid])
                add(f0,f0+2,'namedSideOrCapClass' if t in (0x8040,0x8049) else 'namedClassUnknown')
                add(f0+2,f0+4,'namedNullContext')
                add(f0+4,f0+6,'namedFeatureRefTag')
                add(f0+6,f0+8,'namedDocumentSlot')
                add(f0+8,f0+12,'namedSourceFeature')
                add(f0+12,f0+16,'namedSecondWordUnknown')
                if t in (0x8040,0x8049):
                    add(f0+16,f0+20,'namedSideOrCapKey')
                    add(f0+20,f0+28,'namedTailUnknown')
            assert len(slots)==4
            if j+1<n:
                assert keys[j+1]-keys[j]==1+2*len(slots)
            named.append([p,keys[j],slots])
        add(a,a+2,'listShortTag')
        add(a+2,a+4,'count')
        for p in offsets:
            for x,y,k in (
                (0,2,'componentTag'),(2,4,'unitClassTag'),(4,6,'unitHeader'),
                (6,11,'unitFlagWordsUnknown'),(11,15,'bodyAtom'),(15,19,'secondBodyWordUnknown'),
                (19,47,'unitPrefixUnknown'),(47,63,'unitSentinels'),(63,84,'unitTailUnknown'),
                (84,86,'localEdgeReference'),(86,148,'componentTailUnknown')):
                add(p+x,p+y,k)
        picked[owner]=dict(atom=atom,second=second,count=n,start=a,end=z,parameters=dimensions,
                           components=rows,earlier=named)
    assert picked.keys()==CASES.keys()
    report=dict(file=SHA,stream=9,save=c,features=picked,fields=sorted(fields),
                localGaps=sum(v['count']-1 for v in picked.values()),wrongOrderGaps=0)
    if str(dest)=='-':
        del report['fields']
        print(json.dumps(report,separators=(',',':')))
    else:
        dest.write_text(json.dumps(report,separators=(',',':'),sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
