"""Match both axis reference version words to the enclosing feature."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{x}') for x in (183,203,268)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml,body,history
from topology_naming_rows import indexed_seconds

BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
MARK=struct.pack('<i',-12345)


def main(root,maps,references,out):
    W=defaultdict(list)
    for r in json.loads(references.read_text())['rows']:
        W[r[0],r[1]].append(r)
    C=Counter();forms=Counter();rows=[]
    for f in inputs(root,maps):
        d,c=f['sha'][:8],f['version']
        if not any(k[0]==d for k in W):
            continue
        ss={s['type']:s for s in f['streams']}
        kw=ss.get('KeyWords') or ss.get('KeyWords__ZLB')
        names={(int(v.get('id')),v.get('Name')) for v in xml(kw) if v.get('id') and v.get('Name')}
        try:
            releases,_=history(ss['History'])
        except BAD:
            releases=set()
        recorded={k for k,_ in releases}
        for s in f['streams']:
            i,b=s['id'],s['data']
            if not W[d,i]:
                continue
            ns=sorted((p,z,k) for p,z,k,n in candidates(b,features_tag(b)) if (k,n) in names)
            clocks=indexed_seconds(b,c,names)
            for r in W[d,i]:
                a=r[3];previous=next(j for j in range(len(ns)-1,-1,-1) if ns[j][0]<a)
                start,p,owner=ns[previous]
                next_at=ns[previous+1][0] if previous+1<len(ns) else len(b)
                data,_=body(b,p,next_at,c)
                if not data:
                    C['axisNodeUnread']+=1
                    continue
                created,_,changed=struct.unpack_from('<III',b,data[1]+21)
                first_pose,second_ref,second_pose=r[8:11]
                gap=second_pose[0]-second_ref[4]
                extents=((first_pose[0]-gap,first_pose[0]),(second_ref[4],second_pose[0]))
                first=b[slice(*extents[0])]
                other=b[slice(*extents[1])]
                C['identicalLinkMetadata']+=first==other
                clock=[False,False]
                values=[]
                for j,(x,y) in enumerate(extents):
                    m=x+30
                    end=m
                    while end+4<=y and b.startswith(MARK,end):
                        end+=4
                    count=(end-m)//4
                    if count not in (2,3) or end+8>y:
                        C['versionMarkerRunUnread']+=1
                        continue
                    zero,v=struct.unpack_from('<II',b,end)
                    if not 3300<=v<=22000 or zero:
                        C['unexpectedVersionOrSpacer']+=1
                        continue
                    c2=struct.unpack_from('<I',b,x-4)[0]
                    clock[j]=c2 in clocks.get(r[5+j],())
                    C['blocks']+=1
                    C['equalsFeatureLastChange']+=v==changed
                    C['equalsFeatureCreation']+=v==created
                    C['equalsFileRelease']+=v==c
                    C['matchesSaveHistory']+=v in recorded
                    C['sourceClockMatches']+=clock[j]
                    C['shiftedWordMatchesLastChange']+=sum(struct.unpack_from('<I',b,end+4+k)[0]==changed for k in (-2,2))
                    forms[c,count]+=1
                    values.append([x,y,m,end,end+4,v,int(clock[j])])
                C['bothClockMatches']+=all(clock)
                C['neitherClockMatches']+=not any(clock)
                C['mixedClockMatches']+=clock[0]!=clock[1]
                rows.append([d,i,c,a,owner,created,changed,values])
    out.write_text(json.dumps(dict(counts=C,byRelease=[[a,b,n] for (a,b),n in sorted(forms.items())],
                                   rows=sorted(rows)),sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
