from collections import Counter, defaultdict
import json
import re
import struct
import sys
from pathlib import Path

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,191,203,330)]
from arrays import inputs
from manager import headers, manager, string
from feature_nodes import xml
from external_document_spans import read, simple_name

W=defaultdict(list)
J=json.load(open(sys.argv[3]))
V=json.loads(Path(__file__).with_name('earlier-reference-offsets.json').read_text())
for r in J['rows']:
    W[r[0]].append(r)
relevant=defaultdict(list)
for r in V:
    relevant[r[0],r[1]].append(r)

C=Counter()
rows=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d=f['sha'][:8]
    if d not in W:
        continue
    S={s['name']:s for s in f['streams']}
    types={s['type']:s for s in f['streams']}
    hs,_=headers(types['CMgrHdr2']['data'], f['version'])
    hdr={r[4]:(r[3],r[6]) for r in hs}
    mr={r[3]:r[4] for r in manager(types['CMgr']['data'])}
    K=types.get('KeyWords') or types.get('KeyWords__ZLB')
    ids={int(x.get('id')) for x in xml(K) if x.get('id')}
    for w in W[d]:
        _,name,code,first,_,_,_,_,targets,_,docs,frs,visual,classes,units,component=w
        cfg=S[name]
        rf=S[name+'-ResolvedFeatures']
        con=int(re.search(r'Config-(\d+)$',name)[1])
        b=cfg['data']
        after=rf['data']
        initial=b.index(b'moNodeName_c')+len('moNodeName_c')
        _,part_name=string(b,initial)
        for index,n,role,a,end,klass in targets:
            C['configurationTargets']+=1
            C['referenceWords']+=n
            if role!='moExtObject_c' or end is None:
                C['unresolvedReferenceWords']+=n
                rows.append([d,cfg['id'],rf['id'],code,con,index,n,None])
                continue
            C['typedDocumentObjects']+=1
            ext=bytes((255,255,1,0,13,0))+b'moExtObject_c'
            assert b[a:a+len(ext)]==ext
            h,names,pre,extra,z,stop,label=read(b,a+len(ext),code)
            assert len(h)==len(names)==2 and stop+12==end
            C['independentDocumentLayout']+=1
            matches=[i for i,(_,v) in hdr.items() if v==label]
            mgr=[i for i,v in mr.items() if v==label]
            doc=simple_name(names[1])
            flags=[simple_name(names[0])==doc,doc==simple_name(part_name),
                   matches==[con], mgr==[con],hdr.get(con,(0,None))[0]==1]
            for key,flag in zip(('pathBasenameMatches','partNodeMatches','headerOwnConfigMatches','managerOwnConfigMatches','activeConfig'),flags):
                C[key]+=flag
                C[key+'ReferenceWords']+=n*flag
            if flags[2] is False:
                C['emptyTargetConfigName']+=not label
                C['documentNameOtherConfig']+=bool(matches)
            offsets=[]
            for r in relevant[d,rf['id']]:
                if r[5]!=index:
                    continue
                at,tag,slot,id0=r[3:7]
                assert struct.unpack_from('<HHI',after,at)==(tag,slot,id0)
                id1,stamp=struct.unpack_from('<II',after,at+4)
                assert id1==id0 and at+12<=len(after) and tag&0x8000 and tag!=0xffff
                assert (tag&0x7fff,index) in ((52,55),(67,70))
                assert any(ref[0]==(tag&0x7fff)+1 and ref[2] is not None for ref in frs)
                assert component==0x802b and classes[-1]==[43,'moUnitComponent_c']
                assert len(units)==17 and units[1][1]==units[0][1]=='moLengthUserUnits_c'
                C['copiedFeatureClassVerified']+=1
                C['rawReferenceRepeated']+=1
                C['featureInKeywords']+=id0 in ids
                C['shiftedSlotEqualsTarget']+=sum(struct.unpack_from('<H',after,at+2+x)[0]==slot for x in (-2,2))
                offsets.append([at,tag,id0,stamp,int(id0 in ids)])
            assert len(offsets)==n
            rows.append([d,cfg['id'],rf['id'],code,con,index,n,[a,end,z,stop,flags,matches,mgr,offsets]])
print(json.dumps({'counts':C,'rows':sorted(rows)},indent=2,sort_keys=True))
