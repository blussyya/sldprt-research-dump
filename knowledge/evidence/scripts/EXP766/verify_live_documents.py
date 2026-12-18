from collections import Counter, defaultdict
import json
import struct
import sys
from pathlib import Path

P = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(P/f'EXP{j}') for j in (183,191,203,330)]
from arrays import inputs
from manager import headers, manager, string
from feature_nodes import xml, candidates, features_tag
from external_document_spans import declaration, read, simple_name

W=defaultdict(list)
for d,i,c,a,t,slot,feature in json.load(open(sys.argv[3])):
    assert c==10000
    W[d,i].append([a,t,slot,feature])
V={(r[0],r[1]):r[-1] for r in json.load(open(sys.argv[4]))['rows']}
S={r[0]:r for r in json.load(open(sys.argv[5]))['rows']}
C=Counter()
out=[]
seen=set()
for f in inputs(*map(Path,sys.argv[1:3])):
    d=f['sha'][:8]
    if not any(k[0]==d for k in V) or d in seen:continue
    seen.add(d)
    types={s['type']:s for s in f['streams']}
    streams={s['name']:s for s in f['streams']}
    hdr={v[4]:(v[3],v[6]) for v in headers(types['CMgrHdr2']['data'],10000)[0]}
    mgr={v[3]:v[4] for v in manager(types['CMgr']['data'])}
    kw=types.get('KeyWords') or types['KeyWords__ZLB']
    names={(int(n.get('id')),n.get('Name')) for n in xml(kw) if n.get('id') and n.get('Name')}
    ids={int(n.get('id')) for n in xml(kw) if n.get('id')}
    for s in f['streams']:
        k=d,s['id']
        if k not in V:continue
        r=V[k]
        q=S[d]
        assert f['version']==10000 and q[6] is None and q[27] and q[3]==q[5]
        assert s['type']=='Config-N-ResolvedFeatures'
        cfgname=s['name'].removesuffix('-ResolvedFeatures')
        assert cfgname==q[1]
        config_id=int(cfgname.rsplit('-',1)[1])
        b,g=s['data'],streams[cfgname]['data']
        assert struct.unpack_from('<I',b)[0]==q[3] and len(g)==q[4]
        seed_class={j:n for j,n,_ in q[-2]}
        matches=[obj for obj in q[10] if obj[2] and obj[1]==q[7]]
        head,=matches
        known={}
        for j,a,z in head[3]:
            h=a+(6+struct.unpack_from('<H',g,a+4)[0] if g[a:a+2]==b'\xff\xff' else 2)
            y,value=string(g,h)
            assert y==z
            known[j]=value
        part_at=g.index(declaration('moNodeName_c'))+len(declaration('moNodeName_c'))
        _,part_title=string(g,part_at)
        fr,doc,*_=r['typedTargets']
        ref,role,p,z=fr
        idx,kind,a,end=doc
        assert role=='moFR_c' and kind=='moExtObject_c' and doc[0]==fr[0]+1
        assert b.startswith(declaration(role),p) and a==p+len(declaration(role))
        assert seed_class[struct.unpack_from('<H',b,a)[0]&0x7fff]==kind
        handles,extra,_,_,_,v,config_name=read(b,a+2,10000)
        vals=iter(extra)
        titlepath=[known[struct.unpack_from('<H',b,h[0])[0]] if len(h)==2 else next(vals) for h in handles]
        assert simple_name(titlepath[0])==simple_name(titlepath[1])==simple_name(part_title)
        assert hdr[config_id]==(1,config_name) and mgr[config_id]==config_name
        assert v+12==end and end+8==z
        profile=r['checkedOriginalProfile']
        owner,stamp=struct.unpack_from('<II',b,end)
        assert owner==profile[5]
        index=dict((o,j) for o,_,j,n in candidates(b,features_tag(b)) if (j,n) in names)
        assert index[profile[4]+len(declaration('moExtrusion_c'))]==owner
        assert index[profile[0]+len(declaration('moProfileFeature_c'))]==profile[1]
        assert len(r['noteCloseProof'])==7 and r['noteCloseProof'][0]==r['noteCloseProof'][1] and r['noteCloseProof'][2]==r['noteCloseProof'][3]
        assert r['originProof'] and r['arrayProof']
        assert len(r['sequentialDisplays'])==2 and len(r['displaySketchProof'])==2
        assert all(v[4] in (0,1) and v[-2]==(v[4]==0) for v in r['oldDimProof'])
        row=[]
        for at,tag,slot,feature in W[k]:
            actual,which,number,stored=struct.unpack_from('<HHII',b,at)
            assert actual==tag==0x8000|(ref-1) and which==slot==idx and number==feature and number in ids
            assert z<at
            row.append([at,tag,slot,feature])
            C['shiftedLinkMatches']+=sum(struct.unpack_from('<HH',b,at+j)==(tag,idx) for j in (-2,2))
        C['checkedFeatureStreams']+=1
        C['links']+=len(row)
        C['sameDocumentAndConfig']+=len(row)
        C['word0Distances']+=sum(v[4]==0 for v in r['oldDimProof'])
        C['word1Distances']+=sum(v[4]==1 for v in r['oldDimProof'])
        C['typedDisplayObjects']+=len(r['sequentialDisplays'])
        out.append([d,s['id'],config_id,q[3],idx,ref,a,end,owner,r['noteCloseProof'],r['originProof'],r['arrayProof'],profile,row])
assert len(out)==len(V)==18
assert C['links']==591 and C['shiftedLinkMatches']==0
print(json.dumps(dict(counts=C,rows=sorted(out)),indent=2,sort_keys=True))
