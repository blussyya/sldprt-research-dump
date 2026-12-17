"""EXP-570. Join downstream unique IDs to native face incidence."""
import gzip
import hashlib
import json
import lzma
import re
import struct
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183,191,203)]
from arrays import u16, u32
from feature_nodes import inputs
from manager import string

DECL = bytes.fromhex('ffff01000e00')+b'uniqueIdInfo_c'
GUID = re.compile(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',re.I)


def tags(b,a):
    p=a-8
    tag=None
    rows=[]
    kind=None
    fingerprint=None
    for role in ('face','edge'):
        x=p
        n=u32(b,p)
        if not 1<=n<=10000:
            return
        p+=4
        fields=[[x,p,role+'Count']]
        records=[]
        for j in range(n):
            t=p+4
            if b.startswith(DECL,t):
                if role!='face' or j!=0:
                    return
                q=t+len(DECL)
                label='declaredClass'
            else:
                if t+2>len(b):
                    return
                word=u16(b,t)
                if not 0x8000<=word<65535 or tag is not None and tag!=word:
                    return
                tag=word
                q=t+2
                label='classTag'
            z=q+20
            if z>len(b):
                return
            gid=u32(b,p)
            ordinal,style,node,tag1,tag2=struct.unpack_from('<5I',b,q)
            if kind is None:
                kind=style
                fingerprint=(tag1,tag2)
            if kind!=style or fingerprint!=(tag1,tag2):
                return
            fields.extend([[p,t,'lookupId'],[t,q,label],[q,q+4,'roleOrdinal'],
                           [q+4,q+8,'sharedWordUnknown'],[q+8,q+12,'savedNodeId'],
                           [q+12,z,'sharedKeyUnknown']])
            records.append((gid,ordinal,node))
            p=z
        rows.append((role,records,fields))
    return p,rows


def suffix(b,p):
    if p+48>len(b) or u32(b,p)!=0:
        return None
    n=u32(b,p+4)
    if not 1<=n<=8:
        return None
    q=p+8+4*n
    if b[q:q+36]!=bytes(36):
        return None
    a=q+36
    if b[a:a+4]!=b'\xff\xfe\xff\x24':
        return None
    z,guid=string(b,a)
    if not GUID.fullmatch(guid) or z+12!=len(b) or u32(b,z+8):
        return None
    return [[p,p+4,'tailInitialZero'],[p+4,p+8,'tailWordCount'],
            [p+8,q,'tailWordsUnknown'],[q,a,'tailZeroRunUnknown'],
            [a,z,'tailGuid'],[z,z+8,'tailKeyUnknown'],[z+8,z+12,'tailFinalZero']]


def evidence(path,count,compressed):
    raw=compressed.decompress(path.read_bytes())
    assert hashlib.sha256(raw).hexdigest()==json.loads(count.read_text())['rangesSHA256']
    return json.loads(raw)


def inspect_native(native,records,stream_name,item_rows):
    checks=[]
    own=''
    for body in native:
        byid={n:t for _,n,t in body['nodes']}
        ptr={x:t for x,_,t in body['nodes']}
        g=Counter()
        for role,table,k in (('face',records['face'],14),('edge',records['edge'],16)):
            g[role+'Checked']=len(table)
            for _,_,node in table:
                g[role+'SameTypeId']+=byid.get(node)==k
                g[role+'SameTypePtr']+=ptr.get(node)==k
                g[role+'ShiftedIdMinusOne']+=byid.get(node-1)==k
                g[role+'ShiftedIdPlusOne']+=byid.get(node+1)==k
            g[role+'DistinctIds']=len({node for _,_,node in table})
            g[role+'NativeCount']=sum(t==k for t in byid.values())
        same=body['stream']==stream_name.replace('DownstreamIdData','Partition')
        typed=same and not body['errors'] and all(
            g[role+'Checked']==g[role+'SameTypeId']==g[role+'DistinctIds']==g[role+'NativeCount']
            for role in ('face','edge'))
        checks.append(dict(nativeStream=body['stream'],offset=body['offset'],sameConfiguration=same,
                           completeTypeBijection=typed,counts=g))
        if not typed:
            continue
        assert not own
        own=body
    if not own:
        return checks,{},[]
    C=Counter()
    missed=[]
    face={i:n for i,_,n in records['face']}
    edge={i:n for i,_,n in records['edge']}
    adjacent={n:set(f) for n,f,_ in own['incidence']}
    corner={n:(x,y,set(a),set(z),l,r) for n,x,y,a,z,l,r in own['ordered']}
    for p,which,ids in item_rows:
        key=len(face)+1 if which is None else which+1
        n=edge.get(key)
        if n not in adjacent or len(ids)!=4 or any(i not in face for i in ids):
            C['unresolved']+=1
            guesses=[]
            if len(ids)==4 and all(i in face for i in ids):
                fs=[face[i] for i in ids]
                for node,(x,y,_,_,neighbors,_) in corner.items():
                    if [x,y,neighbors[1],neighbors[0]]==fs:
                        guesses.append(node)
            C['missingEdgeHasUniqueFourFaceCandidate']+=len(guesses)==1
            missed.append((p,key,n is not None,len(ids),sum(i in face for i in ids),sorted(guesses)))
            continue
        fs=[face[i] for i in ids]
        both=adjacent[n]
        C['checked']+=1
        C['firstTwoEqualEdgeFaces']+=set(fs[:2])==both
        x,y,a,z,neighbors,opposite=corner[n]
        C['allFourMatchNativeOrder']+=fs==[x,y,neighbors[1],neighbors[0]]
        C['swappedNeighborOrderFits']+=fs==[x,y,neighbors[0],neighbors[1]]
        C['oppositeFinNeighborsFit']+=fs==[x,y,opposite[0],opposite[1]]
        C['cornersBothVisitEdgeEndpointFaces']+=fs[2] in a|z and fs[3] in a|z
        C['cornersFollowFinOrder']+=fs[2] in a and fs[3] in z
        C['cornersReverseFinOrder']+=fs[2] in z and fs[3] in a
        if x!=y:
            C['differentTwoFinFaces']+=1
            C['firstRowSameAsFirstFin']+=fs[0]==x
            if fs[0]!=x:
                a,z=z,a
            C['cornersFollowFirstFaceOrder']+=fs[2] in a and fs[3] in z
            C['cornersReverseFirstFaceOrder']+=fs[2] in z and fs[3] in a
            for f,options in ((fs[2],z-both),(fs[3],a-both)):
                C['cornerHasSingleOtherFace']+=len(options)==1
                C['cornerPicksSingleOtherFace']+=len(options)==1 and f in options
        for shift in (-1,1):
            if (other:=edge.get(key+shift)) in adjacent:
                C[f'shifted{shift}Checked']+=1
                C[f'shifted{shift}Fit']+=set(fs[:2])==adjacent[other]
    return checks,C,missed


def main(root,maps,native_path,prefixes,prefix_counts,items,item_counts,target):
    native=json.loads(native_path.read_text())
    anchors={}
    for sha,i,_,_,_,groups in evidence(prefixes,prefix_counts,gzip):
        for role,first,_,later in groups:
            if role=='edge':
                anchors[sha[:8],i]=[(first[6],None),*((r[7],r[-1]) for r in later)]
    item_offsets={}
    for d,i,r in evidence(items,item_counts,lzma):
        item_offsets[d,i,r[0][0]+30]=[a for a,_,k in r if k=='pairLocalId']
    spans=[]
    report={}
    for f in inputs(root,maps):
        d,c=f['sha'][:8],f['version']
        for s in f['streams']:
            i=s['id']
            if (d,i) not in anchors:
                continue
            b=s['data']
            a=b.index(DECL)
            assert a>=16 and b.count(DECL)==1
            parsed=tags(b,a)
            assert parsed is not None
            end,rows=parsed
            r={role:table for role,table,_ in rows}
            count=Counter()
            for shift in (-2,2):
                count[f'shiftedTable{shift}']+=tags(b,a+shift) is not None
            for role,t,fld in rows:
                count[role+'OrdinalPermutation']+=sorted(j for _,j,_ in t)==list(range(len(t)))
            allids=[i for v in r.values() for i,_,_ in v]
            count['uniqueGlobalIds']=len(set(allids))
            count['completeOneBasedIdRun']+=sorted(allids)==list(range(1,len(allids)+1))
            count['headerRowCountMatches']+=u32(b,a-16)==len(allids)
            fields=[[a-16,a-12,'tailTotalWord'],[a-12,a-8,'tailAfterTotalZeroUnknown']]
            fields.extend(x for _,_,v in rows for x in v)
            last=suffix(b,end)
            if last:
                fields.extend(last)
            tested,fit,missing=inspect_native(native[d],r,s['name'],[
                (p,k,[u32(b,j) for j in item_offsets[d,i,p]])
                for p,k in anchors[d,i] if (d,i,p) in item_offsets
            ])
            if not any(v['completeTypeBijection'] for v in tested):
                fields=[[x,y,'savedNodeIdUnknown' if k=='savedNodeId' else k] for x,y,k in fields]
            if not count['headerRowCountMatches']:
                fields[0][2]='tailTotalWordUnknown'
            spans.append([d,i,fields])
            report[d]=dict(saveCode=c,faceRows=len(r['face']),edgeRows=len(r['edge']),checked=count,
                           suffixClosed=bool(last),lastTableOffset=end,sameBody=tested,incidence=fit,
                           notCompared=missing)
    raw=json.dumps(sorted(spans),separators=(',',':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(files=report,rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
