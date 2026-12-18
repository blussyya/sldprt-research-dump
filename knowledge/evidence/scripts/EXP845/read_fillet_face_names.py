"""EXP-845. Read four-face names for the checked modern fillet selections."""
import json
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP837'))
from read_versioned_split_selections import inputs,candidates,features_tag,xml

SENT=bytes.fromhex('7dc39425ad49b254')*2
Q={
    '44afdb7c':(8,12000,38,10144,11728,12,'33813601'),
    '07ff8da1':(8,12000,66,55979,57075,8,'36803900'),
    '41b71219':(9,16000,165,94859,97979,20,'c582c802'),
    '678a73af':(9,16000,1029,543790,555886,72,'6d857005'),
}


def read(f,s,case):
    i,c,owner,start,end,count,signature=case
    assert f['version']==c and s['id']==i
    b=s['data']
    K=next(x for x in f['streams'] if x['type'] in ('KeyWords','KeyWords__ZLB'))
    N={(int(x.get('id')),x.get('Name')):x.tag for x in xml(K) if x.get('id') and x.get('Name')}
    F=[(p,j,N[j,k]) for p,_,j,k in candidates(b,features_tag(b)) if (j,k) in N]
    assert max(q for q in F if q[0]<start)[1:]==(owner,'Feature')
    known={j for p,j,_ in F if p<start}
    pattern=bytes.fromhex(signature)
    at=[m.start()+start for m in re.finditer(re.escape(SENT),b[start:end])]
    assert len(at)==count and at[0]==start
    rows=[]
    for a,z in zip(at,at[1:]+[end]):
        T=[]
        for m in re.finditer(re.escape(pattern),b[a+16:z]):
            q=a+16+m.start()-4
            tag,context,featureTag,doc,feature,stamp,key=struct.unpack_from('<4H3I',b,q)
            if not (0x8000<=tag<0xffff and context==0 and feature in known and key<100000):
                continue
            T.append([q,tag,feature,stamp,key])
        assert len(T)==4
        rows.append(dict(row=a,names=T))
    return dict(file=f['sha'],stream=i,save=c,owner=owner,rows=rows)


def main(root,maps,out):
    cases=[]
    for f in inputs(root,maps):
        d=f['sha'][:8]
        if d not in Q or d in {q['file'][:8] for q in cases}:
            continue
        s=next(x for x in f['streams'] if x['id']==Q[d][0] and x['type']=='Config-N-ResolvedFeatures')
        cases.append(read(f,s,Q[d]))
    assert len(cases)==4
    text=json.dumps(sorted(cases,key=lambda q:q['file']),separators=(',',':'))+'\n'
    if str(out)=='-':
        print(text,end='')
    else:
        out.write_text(text)


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
