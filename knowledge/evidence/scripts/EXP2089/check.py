"""Test exact component-property incidence without assigning missing membership."""
from base64 import b64decode
from collections import Counter
from pathlib import Path
from hashlib import sha256
import gzip,json,lzma,re,struct,sys

S=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(S/'EXP301'))
from component_property_rows import COMPONENT,CURVATURE,ROW,prefix
cohorts=json.load(open(sys.argv[2]))
E301={(h,i):r for r in json.load(gzip.open(S/'EXP301/ranges.json.gz')) for h,i,*_ in [r]}
E1586={(h,i)for h,c,i,a,z in json.load(lzma.open(S/'EXP1586/scope.json.xz'))['rows']}
F=json.load(lzma.open(S/'EXP1645/proof.json.xz'))
E1645={(h,i)for h,i,*_ in F['proposed']}|{(h[:8],i)for h,i,*_ in F['shifted']}
T={}
for h,i,a,z,label in F['proposed']:
    if label=='componentProperties.nativeBodyAtomLE32':
        T.setdefault((h,i),[]).append(a)
E2048={r['h']:r for r in json.load(lzma.open(S/'EXP2048/census.json.xz'))['rows']}
D={};footers={}
for l in sys.stdin:
    h,c,streams=json.loads(l)
    for i,n,src in streams:
        m=re.fullmatch(r'(?:Contents/)?Config-(\d+)',n,re.I)
        if not m:continue
        cfg=int(m[1]);b=b64decode(src)
        p=b.find(COMPONENT);z=b.find(CURVATURE,p+len(COMPONENT)) if p>=0 else -1
        a=p+len(COMPONENT)
        count=None;rows=[];exact=False
        if p>=0 and z>=a+7:
            count=struct.unpack_from('<I',b,a+3)[0]
            if count==0:
                exact=b[a:a+3]==bytes.fromhex('020000') and z-a==12 and b[a+3:z]==bytes(9)
            elif 0<count<=(z-a-7)//56:
                rows=[m.start()+a+7 for m in re.finditer(ROW,b[a+7:z]) if prefix(b,m.start()+a+7,z)]
                exact=len(rows)==count and rows[0]==a+7
        archived=E301.get((h,i))
        if archived and exact:
            assert archived[2:7]==[c,p,a,z,count]
            assert [r[0]for r in archived[7]]==rows
        assert (h,cfg) not in D
        saved=[]
        for p0 in T.get((h[:8],i),[]):
            assert p0+8 in rows and b[p0-4:p0]==ROW
            atom,face=struct.unpack_from('<2I',b,p0)
            assert 0<atom<65536 and 0<face<1000000
            saved.append((p0,atom,face))
        footers[h,cfg]=saved
        D[h,cfg]=dict(i=i,digest=sha256(b).hexdigest(),count=count,countExact=exact,
                      anchoredE301=bool(archived and exact),
                      priorFooterScope=(h,i)in E1586,priorFooterFieldEvidence=(h[:8],i)in E1645)
out=[];tot={}
for group,rr in sorted(cohorts.items()):
    C=Counter()
    for r in rr:
        h=r['h'];cfg=r['config']
        C['frames']+=1
        assert (v:=D.get((h,cfg))) is not None
        C['configObserved']+=1
        C['exactZeroCount']+=v['countExact'] and v['count']==0
        C['priorFooterScope']+=v['priorFooterScope']
        C['priorFooterFieldEvidence']+=v['priorFooterFieldEvidence']
        A={k:v for k,v,_ in r['attr']}
        q=E2048.get(h)
        j=[]
        if q and q['cfg']==cfg and q['localDigest']==r['localDigest']:
            j=[x for f in q['local'] if f['at']==r['at'] and f['digest']==r['expandedDigest']
                  for x in f['scope']['bodies'] if x['atom']==A['ATOM_ID_2001']
                  and x['modifier']==A['LAST_BODY_MODIFYING_FEATURE_ID'] and x['member']==r['member']]
        C['exactLocalJoin']+=len(j)==1
        C['ordinalZero']+=r['ordinal']==0
        C['atomIs101PlusOrdinal']+=A['ATOM_ID_2001']==101+r['ordinal']
        C['atom101OrdinalZero']+=A['ATOM_ID_2001']==101 and r['ordinal']==0
        footer=footers[h,cfg]
        equal=[p for p,atom,face in footer if atom==A['ATOM_ID_2001']]
        C['priorCheckedFooterPairs']+=len(footer)
        C['matchingFooterAtomOnly']+=len(equal)
        sourceBodies=None
        if j:
            assert len(j)==1
            assert j[0]['faceCount']==r['faces']
            sourceBodies=sum(len(f['scope']['bodies'])for f in q['sources'])
            C['emptyCanonicalPrimarySupport']+=sourceBodies==0
        out.append(dict(group=group,h=h,cfg=cfg,frame=r['frame'],stream=r['stream'],nativeExactLocal=len(j)==1,
                        frameDigest=r['expandedDigest'],ordinal=r['ordinal'],atomOffset101=A['ATOM_ID_2001']-101,
                        priorPrimaryBodies=sourceBodies,property=v,priorCheckedFooterPairs=len(footer),matchingFooterAtomOnly=equal))
    tot[group]=dict(C)
assert tot['unmarked']['exactZeroCount']==tot['unmarked']['exactLocalJoin']==16
assert tot['unmarked']['priorFooterScope']==tot['unmarked']['priorFooterFieldEvidence']==0
assert tot['sameClassExplicitOne']['atom101OrdinalZero']==2
assert len({r['h']for r in out})==16
print(json.dumps(dict(groups=tot,rows=sorted(out,key=lambda r:(r['group'],r['h'],r['frame']))),sort_keys=True,separators=(',',':')))
