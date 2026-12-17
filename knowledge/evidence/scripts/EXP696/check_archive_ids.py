"""Check fixed archive offsets and flags against independently selected cylinders."""
from collections import Counter,defaultdict
from pathlib import Path
import json,struct,sys
P=Path(__file__).resolve().parent.parent;sys.path[:0]=[str(P/f'EXP{x}') for x in (183,203,204)]
from arrays import inputs
from feature_nodes import xml,candidates,features_tag,body
W=defaultdict(list);B=defaultdict(set); H=Counter();S=defaultdict(set);K=Counter();out=[]
for r in json.load(open(sys.argv[3]))['rows']:
    W[r[0],r[1]].append(r)
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d,c=f['sha'][:8],f['version']
    kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
    names={(int(v.get('id')),v.get('Name')) for v in xml(kw) if v.get('id') and v.get('Name')}
    for s in f['streams']:
        i,b=s['id'],s['data']; todo=W[d,i]
        if not todo:continue
        ns={k:(a,z) for a,z,k,v in candidates(b,features_tag(b)) if (k,v) in names}
        for r in todo:
            a,p,q,key,M=r[3:8]
            ident=key[-2] if key else None
            B[d,i,ident].add(bool(M))
            top=None
            if ident in ns:
                start,z=ns[ident]
                first,flags=struct.unpack_from('<II',b,z-12)
                nb,_=body(b,z,min(a,len(b)),c)
                state=struct.unpack_from('<I',b,nb[3])[0] if nb is not None else None
                top=[start,first,flags,state]
                H['sourceNode']+=1
                H['sourceFlagWhenPresent.'+str(flags)]+=bool(M)
                H['sourceFlagWhenAbsent.'+str(flags)]+=not M
            exact=[m for m in M if m[0]=='final' and len(m[3])==1]
            if exact:
                m=exact[0]
                faces={x[0]:x[1] for x in m[2]}
                face=m[3][0]
                for lo,hi,label in ((a-112,a,'axis'),(a,p,'wrapper'),(p,p+54,'prefix'),(p+54,p+110,'following')):
                    for j in range(lo,min(hi,len(b)-4)):
                        for k in (2,4):
                            v=int.from_bytes(b[j:j+k],'little')
                            for target,value in [('face',face),('body',faces[face]),('sourceFeature',ident)]:
                                if v==value:
                                    index=(label,j-lo,k,target)
                                    K[index]+=1
                                    S[index].add(v)
            out.append([d,i,c,a,ident,bool(M),top])
H['namedGroups']=len(B)
H['bothPresentAndAbsentWithSameSourceNode']=sum(len(v)>1 for v in B.values())
print(json.dumps(dict(counts=H,offsets=[[*k,n,len(S[k])] for k,n in K.most_common(40)],rows=sorted(out)),indent=2,sort_keys=True))
