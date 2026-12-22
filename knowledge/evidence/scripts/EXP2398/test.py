import base64,json,re,struct,sys,zlib
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

S=Path(sys.argv[1]).resolve(); mode=sys.argv[2]
sys.path[:0]=[str(S/'EXP1281')]
import check_config_light_children as L
from feature_nodes import body,clock
raw=(S/'EXP2149/check.py').read_text()
exec(raw[raw.index('def keywords'):raw.index('hist=')])
exec(Path(__file__).with_name('history.inc').read_text())
scope=json.loads((S/'EXP2186/scope.json').read_text())['rows']
assert len(scope)==95 and sum(r[4]-r[3] for r in scope)==24985
W=defaultdict(list)
widths={r[4]-r[3] for r in scope}
if mode=='original':
    for h,i,c,a,z,_,_,n,*_ in scope:W[h,i].append((c,a,z,n))
old=json.loads((S/'EXP2186'/f'{mode}.json').read_text())
known={(r[0],r[1],r[3],r[4]):r[-1] for r in old['rows']}
D=(-4,-2,2,4)
u=lambda b,p:struct.unpack_from('<I',b,p)[0]
def frame(b,p,q):
    return (u(b,p+21),u(b,p+25)),(u(b,p+29),u(b,p+41)),clock(b,q+46)
C=Counter(); result=[]
for h,c,R,history in map(json.loads,sys.stdin):
    N=set()
    for i,n,v in R:
        if re.fullmatch(r'(?:(?:Contents|swXmlContents)/)?KeyWords(?:__ZLB)?',n,re.I):
            try:N.update(keywords(base64.b64decode(v,validate=True),n) or ())
            except (ET.ParseError,ValueError,zlib.error):pass
    rawh=[base64.b64decode(v,validate=True) for _,n,v in R if re.search(r'(?:^|/)History$',n)]
    pairs=set();historyTailBytes=None
    if len(rawh)==1 and history is not None:
        pairs,knownHistory,historyTailBytes=history_pairs(rawh[0])
        assert knownHistory==history
    hist={r[0] for r in history or [] if r[0]>0}; dates={r[1]for r in history or [] if r[1]}
    local=[]
    for i,n,v in R:
        m=re.fullmatch(r'(?:Contents/)?Config-(\d+)',n,re.I)
        if not m:continue
        cfg=int(m[1]); b=base64.b64decode(v,validate=True)
        idx=L.named_nodes(b,N)
        env=L.environment(b,idx,c) if idx else None
        X=W.pop((h,i),[]) if mode=='original' else []
        if mode=='net' and env:
            _,z,rr=env; a=rr[-1]['markerEnd']
            if z-a in widths:X.append((c,a,z,len(b)))
        if not env:
            assert not X
            continue
        _,stop,rr=env
        p,s,q,e=L.tail(b,rr[-1]['end'],stop,c)
        vals=frame(b,p,q)
        siblingsId=idx[b.index(L.ENV)+len(L.ENV)][1]
        masters=[]
        for r in rr:
            z,k,_=idx[r['nodeAt']]
            obj,_=body(b,z,stop,c);assert obj
            masters.append((k,frame(b,obj[1],obj[2])))
        local.append((i,cfg,siblingsId,vals,p,s,q,e,stop,masters,b,X))
    for i,cfg,owner,vals,p,s,q,e,z,masters,b,X in local:
        for cc,a,zz,n in X:
            assert c==cc and z==zz and len(b)==n
            anchor=known.pop((h,i,a,z));assert anchor[:4]==[p,s,q,e] and anchor[-1]==len(masters)
            ver0,ver1,sec=vals
            other=[(j,w,d) for j,w,k,d,*_ in local if w!=cfg and j!=i and k==owner]
            master=[d for k,d in masters]
            bits={'historyTailBytes':historyTailBytes,'uniqueHistory':len(rawh)==1}
            for j,pair in enumerate((ver0,ver1)):
                bits['nonzeroPair'+str(j)]=pair[0]>0 and pair[1]>0
                bits['history'+str(j)]=pair[0] in hist
                bits['historyExactPair'+str(j)]=pair in pairs
                bits['shiftHistoryPair'+str(j)]=[frame(b,p+y,q)[j] in pairs for y in D]
                bits['sameHistoryBuildOtherRelease'+str(j)]=sum(v!=pair[0] and w==pair[1] for v,w in pairs)
                bits['sameHistoryReleaseOtherBuild'+str(j)]=sum(v==pair[0] and w!=pair[1] for v,w in pairs)
                bits['releaseSameAsFile'+str(j)]=pair[0]==c
                bits['releaseEarlierThanFile'+str(j)]=0<pair[0]<c
                bits['releaseLaterThanFile'+str(j)]=pair[0]>c
                bits['sameLightPair'+str(j)]=sum(d[j]==pair for d in master)
                bits['sameLightPairOther'+str(j)]=sum(d[1-j]==pair for d in master)
                bits['sameSiblingPair'+str(j)]=sum(d[j]==pair for _,_,d in other)
                bits['shiftPair'+str(j)]=[sum(d[j]==frame(b,p+y,q)[j] for d in master)for y in D]
            bits['nonzeroClock']=b[q+46:q+54]!=bytes(8)
            bits['clockFitsHistory']=sec in dates
            bits['clockFitsLight']=sum(d[2]==sec for d in master)
            bits['clockReversedFitsLight']=sum(d[2]==clock(b,q+46,True) for d in master)
            bits['shiftClock']=[sum(d[2]==clock(b,q+46+y) for d in master)for y in D]
            bits['completeSameLightTuple']=sum(d==vals for d in master)
            bits['completeSameSiblingTuple']=sum(d==vals for _,_,d in other)
            bits['siblingScope']=len(other)
            C.update({k:int(v) for k,v in bits.items() if type(v) in (int,bool) and k!='historyTailBytes'})
            result.append([h,i,c,cfg,a,z,p,s,q,e,sha256(b).hexdigest(),bits])
assert not W and not known
control=None
if mode=='original':
    native=json.loads((S/'EXP2185/proof.json').read_text())
    assert native['active']==[3] and native['rostersAgree']
    bx={r[3]:r for r in result if r[0]==native['h']}
    nr=[[r[0],len(r[3])]for r in native['rows']]
    assert set(bx)=={cfg for cfg,j in nr}
    assert all(r[-1]['siblingScope']==3 and r[-1]['sameSiblingPair1']==3 for r in bx.values())
    control=dict(h=native['h'],rosters=nr,active=native['active'],equalTailPairScopes=sorted(bx))
print(json.dumps(dict(counts=C,rows=sorted(result),activeControl=control),sort_keys=True,separators=(',',':')))
