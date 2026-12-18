"""EXP-843. Read the older wrap list with nonconsecutive logical edge keys."""
import json
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP837'))
from read_versioned_split_selections import halves,inputs,tag,features_tag,candidates,xml,read_parameter

PART='2f121983'


def read(f,s):
    b=s['data']
    assert (s['id'],f['version'])==(9,16000)
    kw=next(x for x in f['streams'] if x['type'] in ('KeyWords','KeyWords__ZLB'))
    H={(int(x.get('id')),x.get('Name')):x.tag for x in xml(kw) if x.get('id') and x.get('Name')}
    F=[(p,j,H[j,n]) for p,_,j,n in candidates(b,features_tag(b)) if (j,n) in H]
    W=tag('moEmboss_c')
    p=339901
    assert b[p-len(W):p]==W
    assert (p,838,'Feature') in F and (329092,833,'Sketch') in F and (342458,968,'Sketch') in F
    assert max(v for v in F if v[0]<p)==(329092,833,'Sketch')
    count=340082
    n,=halves(b,count,1)
    assert n==4
    literal=tag('moSimpleEdgeIdRep_c')
    a=count+2
    fields=[]
    def mark(start,end,label):
        fields.append([PART,s['id'],start,end,'olderWrapNames.'+label])
    mark(p-len(W),p,'featureClass')
    mark(count,count+2,'nameCount')
    mark(a,a+len(literal),'literalEdgeClass')
    assert b[a:a+len(literal)]==literal
    a+=len(literal)
    exact=[]
    for k in range(n):
        at=a+20*k
        if k:
            assert halves(b,at-2,1)==(0x951d,)
            mark(at-2,at,'shortEdgeClass')
        context,featureTag,doc,feature,stamp,key=struct.unpack_from('<3H3I',b,at)
        assert (context,featureTag,doc,feature,stamp)==(0x151b,0x813c,319,838,1736584340)
        for x,y,t in ((0,2,'contextWordUnknown'),(2,4,'featureReferenceClass'),
                      (4,6,'documentSlotUnknown'),(6,10,'owningFeature'),
                      (10,14,'nativeCreationStamp'),(14,18,'nativePermanentKey')):
            mark(at+x,at+y,t)
        exact.append(dict(row=k,bodyAt=at,feature=feature,stamp=stamp,key=key,
                          shiftedEarlier=struct.unpack_from('<I',b,at+12)[0],
                          shiftedLater=struct.unpack_from('<I',b,at+16)[0]))
    end=a+n*20-2
    keys={r['key'] for r in exact}
    assert [r['key'] for r in exact]==[2,1,7,9] and end==340187
    assert not keys&{r[t] for r in exact for t in ('shiftedEarlier','shiftedLater')}
    q,depth=read_parameter(b,341023,'D1')
    assert (q,depth)==(341055,0.0004)
    mark(q,q+8,'wrapDepthMetres')
    return dict(file=f['sha'],stream=s['id'],save=f['version'],sketch=833,owner=838,stamp=1736584340,
                countAt=count,end=end,depthAt=q,depth=depth,edges=exact,fields=sorted(fields))


def main(root,maps,out):
    f=next(x for x in inputs(root,maps) if x['sha'].startswith(PART))
    s=next(v for v in f['streams'] if v['type']=='Config-N-ResolvedFeatures' and v['id']==9)
    R=read(f,s)
    if str(out)=='-':
        del R['fields']
        print(json.dumps(R,separators=(',',':')))
    else:
        out.write_text(json.dumps(R,separators=(',',':'),sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
