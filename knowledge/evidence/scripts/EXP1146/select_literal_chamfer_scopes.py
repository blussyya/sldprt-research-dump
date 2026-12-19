"""Select literal chamfer scopes with counted-format markers before reading native geometry."""
from collections import Counter
import json
import math
from pathlib import Path
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{n}')for n in (183,203,330,458,1142)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml
from named_scalars import generic
from external_document_spans import declaration
from read_first_named_chamfer_group import MARK,ER

CLASS=declaration('Chamfer_c')


def main(root,maps):
    O=[];C=Counter();seen=set()
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h in seen: continue
        seen.add(h)
        K=next((s for s in f['streams']if s['type']in ('KeyWords','KeyWords__ZLB')),None)
        if K is None:continue
        known={(int(x.get('id')),x.get('Name')):x.tag for x in xml(K)if x.get('id')and x.get('Name')}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b,i=s['data'],s['id']
            if CLASS not in b:
                continue
            try:
                tag=features_tag(b)
                index=[(a,z,j,k)for a,z,j,k in candidates(b,tag)if (j,k)in known]
                fields=list(generic(b,tag,c))
            except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
                C['unreadFeatureHeader']+=1
                continue
            for j,(a,p,owner,key)in enumerate(index):
                if b[a-len(CLASS):a]!=CLASS:
                    continue
                C['literal']+=1
                z=index[j+1][0]if j+1<len(index)else len(b)
                D=[v for at,_,v,n,t in fields if a<at<z and t=='D'and n=='D1']
                A=[v for at,_,v,n,t in fields if a<at<z and t=='D'and n=='D2']
                if len(D)!=1 or len(A)!=1:
                    C['noNamedDistanceAndAngle']+=1;continue
                s0=4 if 6000<=c<=9000 else 0
                d,t=D[0]+s0,A[0]+s0
                length,angle=(struct.unpack_from('<d',b,v)[0]for v in (d,t))
                if not (math.isfinite(length)and math.isfinite(angle)and 1e-9<=length<=1000 and 0<angle<math.pi):
                    C['outOfBoundsDimensions']+=1;continue
                E=[m.start()-22 for m in MARK.finditer(b,a,min(d,t))]
                if not E: C['noSentinels']+=1;continue
                p=E[0]
                if b[p+2-len(ER):p+2]==ER:p=p+2-len(ER)
                n=struct.unpack_from('<H',b,p-2)[0]
                if not 0<n<=len(E):
                    C['nonFirstCount']+=1;continue
                O.append(dict(file=h,stream=i,code=c,owner=owner,at=[a,z],dimOffsets=[d,t],
                              sourceCount=n,sentinels=len(E),d1=length,d2=angle))
    print(json.dumps(dict(counts=C,rows=sorted(O,key=lambda r:(r['file'],r['stream'],r['owner']))),indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
