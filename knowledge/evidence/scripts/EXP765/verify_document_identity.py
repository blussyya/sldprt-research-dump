from collections import Counter,defaultdict
import json
import re
import struct
import sys
from pathlib import Path

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,191,203,330)]
from arrays import inputs
from manager import headers,manager,string
from feature_nodes import xml
from external_document_spans import read,simple_name

W=defaultdict(list)
for name in sys.argv[3:4]:
    for r in json.load(open(name))['rows']:
        W[r[0]].append(r)
R=defaultdict(list)
for r in json.load(open(sys.argv[4])):
    R[r[0],r[1]].append(r)
ext=bytes((255,255,1,0,13,0))+b'moExtObject_c'
C=defaultdict(Counter)
results=[]
def raw2(b,p):
    return struct.unpack_from('<H',b,p)[0]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d=f['sha'][:8]
    if d not in W:continue
    S={s['name']:s for s in f['streams']}
    types={s['type']:s for s in f['streams']}
    hs,_=headers(types['CMgrHdr2']['data'],f['version'])
    hdr={r[4]:(r[3],r[6]) for r in hs}
    mgr={r[3]:r[4] for r in manager(types['CMgr']['data'])}
    K=types.get('KeyWords') or types['KeyWords__ZLB']
    ids={int(x.get('id')) for x in xml(K) if x.get('id')}
    for row in W[d]:
        _,name,c,_,_,_,err,_,targets,_,docs,frs=row[:12]
        if not docs:continue
        G=C[c]
        cfg=S[name]
        rf=S[name+'-ResolvedFeatures']
        con=int(re.search(r'Config-(\d+)$',name)[1])
        b,after=cfg['data'],rf['data']
        start=b.index(b'moNodeName_c')+len('moNodeName_c')
        _,part_name=string(b,start)
        hd={}
        meta={}
        cls=docs[0][0]-1
        for idx,a,end,decor,flags in docs:
            if end is None:continue
            literal=b.startswith(ext,a)
            if literal: origin=a+len(ext)
            else:
                if raw2(b,a)!=(0x8000|cls):continue
                origin=a+2
            spans,_,_,_extras,z,stop,config=read(b,origin,c)
            assert stop+12==end and len(spans)==len(decor)==2
            labels=[]
            for field,metadata in zip(spans,decor):
                p,x=field[:2]
                if len(field)==2:
                    assert raw2(b,p) in hd and metadata[0] is None
                    label=hd[raw2(b,p)]
                else:
                    q,label=string(b,x)
                    assert q==field[2]==metadata[2] and p==metadata[1]
                    assert metadata[0] not in hd
                    hd[metadata[0]]=label
                labels.append(label)
            meta[idx]=[a,end,literal,config,*labels]
        for idx,n,role,a,end,_ in targets:
            if role!='moExtObject_c' or end is None or idx not in meta:continue
            a,end,literal,config,path,title=meta[idx]
            gid=[j for j,(_,v) in hdr.items() if v==config]
            mid=[j for j,v in mgr.items() if v==config]
            flags=[simple_name(path)==simple_name(title),simple_name(title)==simple_name(part_name),
                   gid==[con],mid==[con],hdr.get(con,(0,None))[0]==1]
            G['targets']+=1
            G['rawRefs']+=n
            G['literalTargets']+=literal
            for key,flag in zip(('pathAndName','sameDocument','sameHeaderConfig','sameManagerConfig','active'),flags):
                G[key]+=int(flag)
                G[key+'Refs']+=n*int(flag)
            points=[]
            for q in R[d,rf['id']]:
                if q[5]!=idx:
                    continue
                p,tag,ref,feature=q[3:7]
                marker,slot,fid,t=struct.unpack_from('<HHII',after,p)
                assert slot==ref==idx and tag==marker and feature==fid
                assert tag&0x8000 and tag!=0xffff
                assert (tag&0x7fff) in [j for j,n,_ in row[-2] if n=='moFR_c']
                G['independentArchiveClassRefs']+=1
                G['keywordsRefs']+=fid in ids
                G['offsetControlRefs']+=sum(raw2(after,p+2+x)==slot for x in (-2,2))
                points.append([p,tag,fid,int(fid in ids)])
            assert len(points)==n
            results.append([d,c,cfg['id'],rf['id'],con,idx,a,end,int(literal),n,flags,gid,mid,points])
print(json.dumps(dict(counts=C,rows=sorted(results)),indent=2,sort_keys=True))
