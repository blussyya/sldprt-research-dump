"""Check ModelStamps words with independently framed header and configuration witnesses."""
import base64
from collections import Counter, defaultdict
from hashlib import sha256
import json
import lzma
from pathlib import Path
from struct import error, unpack_from
import sys

root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root/'EXP210'))
from header_logs import read as log
from manager import headers, manager
fmt=lambda o:json.dumps(o,separators=(',',':'),sort_keys=True)
feature={q['h']:q for g in ('original','net')
         for q in json.loads(lzma.decompress((root/'EXP1619'/f'{g}.json.xz').read_bytes()))['rows']}
u32=lambda b,p:unpack_from('<I',b,p)[0]
shift=(-4,-2,2,4)
why=defaultdict(Counter); out=[]
src=lambda q,k:base64.b64decode(q[k]) if q[k] is not None else None
for line in sys.stdin:
    q=json.loads(line); group=q['g']; h=q['h']; c=q['c']; ct=why[group]
    ct['files']+=1
    b=src(q,'ModelStamps')
    if b is None:ct['missing']+=1;continue
    if len(b)!=12:ct['lengthNot12']+=1;continue
    ct['length12']+=1
    w=unpack_from('<3I',b)
    header=src(q,'Header2')
    d=feature[h]
    assert d['code']==c and d['ids']==q['nativeIds']
    # Membership and flag/name checks never consult a ModelStamps word.
    copies=[i for i,data in q['models'] if header and base64.b64decode(data)==header]
    header_rows=[]; manager_rows=[]
    try:
        if (lob:=src(q,'CMgrHdr2')):header_rows=headers(lob,c)[0]
    except (AssertionError,TypeError,ValueError,IndexError,error):ct['badCMgrHdr2']+=1
    try:
        if (lob:=src(q,'CMgr')):manager_rows=manager(lob)
    except (AssertionError,TypeError,ValueError,IndexError,error):ct['badCMgr']+=1
    roster=bool(header_rows and manager_rows) and len(header_rows)==len(manager_rows) and (
        {(r[4],r[6])for r in header_rows}=={(r[3],r[4])for r in manager_rows})
    active=[r for r in header_rows if r[3]]
    refs=[r[4] for r in header_rows if r[5]==w[1] and w[1]]
    features=d.get('xml')
    known_features=features is not None and features in d.get('typedModels',[])
    one_model=len(q['nativeIds'])==1 and len(header_rows)==1
    m=None
    if len(active)==1 and roster:
        a=active[0];i=a[4]
        if manager_rows[0][3]==i and i in q['nativeIds']:
            ct['uniqueFlagManagerPhysical']+=1
            if ((not known_features or features==i) and (len(copies)!=1 or copies==[i])
                and (known_features or copies==[i] or one_model)):
                # Row's ID and stamp directly follow its first counted name; footer value is a distinct field.
                from manager import string
                offset=string(src(q,'CMgrHdr2'),a[0]+4)[0]+4
                co=src(q,'CMgrHdr2'); assert u32(co,offset)==a[5]
                shifted=[x for x in shift if 0<=offset+x<=len(co)-4 and u32(co,offset+x)==w[1]]
                m={'id':i,'offset':offset,'match':bool(w[1] and a[5]==w[1]),'unique':refs==[i],
                   'shifted':shifted,'controls':[s for s,ok in zip(('typedFeatures','exactHeader','singlePhysical'),(known_features and features==i,copies==[i],one_model))if ok]}
                ct['independentActiveScope']+=1
                ct['activeExact']+=m['match'];ct['activeUnique']+=m['match'] and m['unique']
                ct['activeShiftedHits']+=len(shifted)
                if not m['match']:ct['activeMismatch']+=1
    positions=[]
    for i,data in [(-1,q['Header2']),*q['models']]:
        if data is None or not w[0] or not w[2]:continue
        t=base64.b64decode(data)
        try:e,*_=log(t,c)
        except (AssertionError,TypeError,ValueError,IndexError,error):continue
        v=[j for j in range(e,min(len(t)-15,e+512))if u32(t,j)==w[2] and u32(t,j+12)==w[0]]
        if len(v)!=1:continue
        j=v[0]
        alt=[x for x in shift if e<=j+x and j+x+16<=len(t) and u32(t,j+x)==w[2] and u32(t,j+x+12)==w[0]]
        positions.append([i,e,j,alt,sha256(t).hexdigest(),w[2]==w[0]])
    ct['pairedCopiesInPrimary']+=any(p[0]==-1 for p in positions)
    ct['pairedCopiesInConfig']+=any(p[0]>=0 for p in positions)
    ct['zeroAny']+=0 in w
    for i,v in enumerate(w):ct[f'word{i}HistoryExact']+=v in q['historyTimes']
    for i in range(3):
        for j in range(i+1,3):ct[f'equalWords{i}{j}']+=w[i]==w[j]
    row=dict(h=h,g=group,c=c,streamDigest=sha256(b).hexdigest(),headers=positions,active=m,
             activeCandidateIds=refs,zero=[i for i,v in enumerate(w)if not v])
    out.append(row)
print(fmt(dict(counts=why,rows=sorted(out,key=lambda r:r['h']))))
