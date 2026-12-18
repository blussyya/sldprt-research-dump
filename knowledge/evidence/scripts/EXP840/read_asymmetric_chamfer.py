"""EXP-840. Read the owned chamfer selection and its distance and angle."""
from collections import Counter
import json
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP837'))
from read_versioned_split_selections import halves,inputs,features_tag,candidates,xml,read_parameter

Q='31596c7e'
SENT=bytes.fromhex('7dc39425ad49b254')*2
ITEM=bytes.fromhex('05820100000000000000040000000002000000000000')
NAME=bytes.fromhex('36803900')


def check(f,s):
    i,b=s['id'],s['data']
    assert i==9 and f['version']==16000
    kw=next(x for x in f['streams'] if x['type'] in ('KeyWords','KeyWords__ZLB'))
    K={(int(x.get('id')),x.get('Name')):x.tag for x in xml(kw) if x.get('id') and x.get('Name')}
    F=[(p,j,K[j,n]) for p,_,j,n in candidates(b,features_tag(b)) if (j,n) in K]
    start,owner,kind=max(q for q in F if q[0]<100542)
    assert (start,owner,kind)==(99823,139,'Feature') and halves(b,start-2,1)==(0x8602,)
    assert (90812,93,'Feature') in F and (81961,88,'Extrusion') in F
    case=dict(file=f['sha'],stream=i,save=f['version'],feature=owner,atom=104,priorFeature=93)
    a,s,z=100542,103824,106788
    rows=[]
    fields=[]
    def mark(x,y,k):
        assert x<y
        fields.append([Q,i,x,y,'asymmetricChamfer.'+k])
    assert halves(b,a,1)==(20,)
    mark(a,a+2,'sourceCount')
    mark(s,s+2,'componentListClass')
    mark(s+2,s+4,'componentCount')
    assert halves(b,s,2)==(0x80c9,20) and halves(b,z,4)==(0x80c9,0,0x80c9,0)
    B=[j.start()+a-len(ITEM) for j in re.finditer(re.escape(SENT),b[a:s])]
    assert len(B)==20 and B[0]==a+2
    C=list(range(s+4,z,148))
    keys=[halves(b,p+84,1)[0] for p in C]
    assert keys==list(range(2165,1993,-9))
    names=Counter()
    known={j for p,j,_ in F if p<start}
    for r,(p,end,t) in enumerate(zip(B,B[1:]+[s],C)):
        y=p+len(ITEM)
        assert b[p:y]==ITEM and b[y:y+16]==SENT
        mark(p,p+2,'namedEdgeClass')
        mark(p+2,y,'namedEdgeFieldsUnknown')
        mark(y,y+16,'namedSentinel')
        entries=[]
        for m in re.finditer(re.escape(NAME),b[y+16:end]):
            h=y+16+m.start()-4
            typ,nul,ref,doc,obj,changed,key=struct.unpack_from('<4H3I',b,h)
            if not (0x8000<=typ<0xffff and nul==0 and obj in known):
                continue
            assert ref==0x8036 and doc==57
            mark(h,h+2,'faceNameClass')
            mark(h+2,h+4,'nameNullContext')
            mark(h+4,h+6,'nameFeatureTag')
            mark(h+6,h+8,'nameDocumentSlot')
            mark(h+8,h+12,'namedEarlierFeature')
            mark(h+12,h+16,'nameFeatureStampUnknown')
            mark(h+16,h+20,'nameRoleWordUnknown')
            entries.append([h,typ,obj,key])
            names[obj]+=1
        assert len(entries)==4
        assert b[t:t+6]==bytes.fromhex('8c842d800200')
        assert struct.unpack_from('<IBII',b,t+6)==(0x8000,0,104,104)
        assert b[t+19:t+47]==bytes(28) and b[t+47:t+63]==b'\xff'*16
        assert b[t+63:t+84]==bytes(21) and b[t+86:t+148]==bytes(62)
        for x,w,k in ((0,2,'componentClass'),(2,4,'unitClass'),(4,11,'unitPrefixUnknown'),
                      (11,15,'bodyAtom'),(15,19,'secondBodyWordUnknown'),(19,47,'unitFieldsUnknown'),
                      (47,63,'unitSentinel'),(63,84,'componentFieldsUnknown'),(84,86,'localEdgeRef'),
                      (86,148,'componentTailUnknown')):
            mark(t+x,t+w,k)
        rows.append(dict(named=p,localRef=keys[-1-r],component=t,nameFrames=entries))
    assert all(keys[i]-keys[i+1]==1+2*len(rows[i]['nameFrames']) for i in range(19))
    d,D=read_parameter(b,107499-32,'D1')
    th,T=read_parameter(b,109235-32,'D2')
    assert (d,D,th,T)==(107499,.0003,109235,1.0471975511966)
    mark(d,d+8,'distanceMetres')
    mark(th,th+8,'angleRadians')
    return dict(case,rows=rows,fields=sorted(fields),earlierFeatureNames=dict(names),
                distance=D,angle=T,distanceAt=d,angleAt=th)


def main(root,maps,out):
    f=next(x for x in inputs(root,maps) if x['sha'].startswith(Q))
    R=check(f,next(s for s in f['streams'] if s['id']==9 and s['type']=='Config-N-ResolvedFeatures'))
    if str(out)=='-':
        del R['fields']
        print(json.dumps(R,separators=(',',':')))
    else:
        out.write_text(json.dumps(R,separators=(',',':'),sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
