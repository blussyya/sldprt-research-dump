"""Place supported old appearance records inside the atlas gaps."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys


def main(proof, selection, out):
    P=json.loads(proof.read_text())
    S=json.loads(selection.read_text())
    gaps=defaultdict(list)
    for h,c,i,j,k,a,z,left,right,n in S:
        gaps[h,i,j].append((a,z,left,right))
    proposals=[]
    counts=Counter()
    gap_states=Counter()
    for h,i,j,c,k,apps,body in P['rows']:
        scope=gaps.pop((h,i,j),())
        fields=[]
        def add(a,z,label):
            assert a<z and label
            fields.append((a,z,'expandedAppearance.'+label))
        for a,z,p,parsed,copies in apps:
            if not any(x<=a<z<=y and l=='light.tailUnknown' for x,y,l,r in scope):
                continue
            add(a,z,'visualPropertiesDeclaration')
            if parsed and copies and any(x<=a<p[-1]<=y and l=='light.tailUnknown' for x,y,l,r in scope):
                s,t,u,v=p
                add(z,z+4,'initialRGB')
                add(z+4,s,'prefixWordsUnknown')
                add(s,t,'firstCString')
                add(t,u,'secondCString')
                add(u,v,'fourScalarFieldsUnknown')
        if body and body[-1]:
            p,_,_,_,u,a,z,shape,_=body
            assert shape and p-u==20 and 32<=z-a<=40
            add(u,u+4,'headerZeroWordUnknown')
            add(u+4,u+8,'contextWordCopiedUnknown')
            add(u+8,u+12,'headerZeroWordUnknown')
            add(u+12,u+16,'headerOneWordUnknown')
            add(u+16,p,'headerMinusOneWordUnknown')
            add(a,a+4,'eofFirstWordUnknown')
            add(a+4,a+8,'eofOneWordUnknown')
            add(a+8,a+12,'contextWordCopiedUnknown')
            add(a+12,a+20,'eofZeroWordsUnknown')
            add(a+20,a+24,'eofOneWordUnknown')
            add(a+24,z,'eofZeroWordsUnknown')
        final=[]
        fields.sort()
        assert all(q[1]<=r[0]for q,r in zip(fields,fields[1:]))
        for a,z,_,_ in scope:
            located=0
            for x,y,label in fields:
                p,q=max(x,a),min(y,z)
                if p<q:
                    final.append((p,q,label))
                    counts[label]+=q-p
                    located+=q-p
            assert located<=z-a
            gap_states['examined']+=1
            gap_states['outsideBefore']+=z-a
            gap_states['located']+=located
            gap_states['closed']+=located==z-a
            gap_states['partial']+=0<located<z-a
        if final:
            proposals.append((h,i,j,final))
    gap_states['notExamined']=sum(map(len,gaps.values()))
    report=dict(labels=counts,gaps=gap_states,rows=proposals)
    out.write_text(json.dumps(report,separators=(',',':'),sort_keys=True)+'\n')
    print(json.dumps(dict(labels=counts,gaps=gap_states),sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
