"""EXP-578. Read downstream role transitions and the appended reference groups."""
import gzip
import hashlib
import json
import lzma
import sys
from collections import Counter
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,191,570)]
from arrays import inputs,u32
from manager import string
from downstream_unique_ids import DECL,GUID,evidence,tags


def main(root,maps,target):
    pre=BASE/'EXP280'
    body=BASE/'EXP569'
    shapes={}
    for d,i,_,_,_,groups in evidence(pre/'ranges.json.gz',pre/'counts.json',gzip):
        rows=[]
        for role,first,_,later in groups:
            rows.append((first[0]-4,first[6],role,True))
            rows.extend((r[0],r[7],role,False) for r in later)
        shapes[d[:8],i]=sorted(rows)
    ends={}
    for d,i,spans in evidence(body/'original-ranges.json.xz',body/'original-counts.json',lzma):
        p=spans[0][0]+30
        ends[d,i,p]=spans[-1][1]
    results={}
    out=[]
    for f in inputs(root,maps):
        d,c=f['sha'][:8],f['version']
        for s in f['streams']:
            i,b=s['id'],s['data']
            if (d,i) not in shapes:
                continue
            records=shapes[d,i]
            end,tables=tags(b,b.index(DECL))
            lookup={k for _,t,_ in tables for k,_,_ in t}
            count=Counter(role for _,_,role,_ in records)
            observed=Counter()
            add=[]
            for j,(a,p,role,first) in enumerate(records):
                if not j or not first or role==records[j-1][2]:
                    continue
                stop=ends[d,i,records[j-1][1]]
                assert a-stop==4
                amount=u32(b,stop)
                observed['postFaceWordEqualsCheckedFaceCount']+=amount==count['face']
                add.append([stop,a,'postFaceCount' if amount==count['face'] else 'postFaceWordUnknown'])
            extras=[t for t in records if t[0]>=end]
            if extras:
                shared=u32(b,end+4)
                assert u32(b,end)==0 and shared==2
                header_end=end+8+4*shared
                assert extras[0][0]==header_end+4
                actual=Counter(role for _,_,role,_ in extras)
                prior={role:len(res) for role,res,_ in tables}
                assert {role:count[role]-prior[role] for role in prior}==actual
                assert u32(b,header_end)==actual['face']
                add.extend([[end,end+4,'appendHeaderZero'],[end+4,end+8,'appendHeaderWordCount'],
                            [end+8,header_end,'appendHeaderWordsUnknown'],
                            [header_end,header_end+4,'appendFaceCount']])
                ids=[]
                for idx,(a,p,role,_) in enumerate(extras):
                    stop=ends[d,i,p]
                    ids.append(u32(b,stop))
                    add.extend([[a,a+4,'appendKeyUnknown'],[stop,stop+4,'appendLookupId']])
                    z=stop+4
                    if idx+1<len(extras):
                        nxt=extras[idx+1]
                        if role!=nxt[2]:
                            assert u32(b,z)==actual['edge']
                            add.append([z,z+4,'appendEdgeCount'])
                            z+=4
                        assert z==nxt[0]
                    else:
                        assert b[z:z+28]==bytes(28)
                        a=z+28
                        y,guid=string(b,a)
                        assert GUID.fullmatch(guid) and y+12==len(b) and u32(b,y+8)==0
                        add.extend([[z,a,'appendGuidPrefixZerosUnknown'],[a,y,'appendGuid'],
                                    [y,y+8,'appendGuidKeyUnknown'],[y+8,y+12,'appendFinalZero']])
                observed['additionalFaces']=actual['face']
                observed['additionalEdges']=actual['edge']
                observed['additionalIds']=len(ids)
                observed['distinctAdditionalIds']=len(set(ids))
                observed['existingIdsInAppendedList']=sum(j in lookup for j in ids)
                observed['appendedIdsShiftingOneHitsExisting']=sum(j+1 in lookup for j in ids)
                assert len(set(ids))==len(ids) and not (set(ids)&lookup)
                assert sorted(ids)==list(range(32,46))+list(range(116,123))
            results[d]=dict(code=c,records=count,counts=observed)
            out.append([d,i,sorted(add)])
    raw=json.dumps(sorted(out),separators=(',',':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(files=results,rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))
if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
