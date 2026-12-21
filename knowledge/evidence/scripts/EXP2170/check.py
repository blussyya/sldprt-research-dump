import base64
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,re,struct,sys

S=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(S/'EXP191'))
from manager import headers, NODE, string, manager
sys.path.insert(0,str(S/'EXP198'))
from appearance import V,U,prefix
sys.path.insert(0,str(S/'EXP210'))
from header_logs import read as log
prior=(S/'EXP2165/check.py').read_text()
exec(compile(prior[prior.index('def U32'):prior.index('for h,c,rs,history in')],str(S/'EXP2165/check.py'),'exec'))
PART=bytes.fromhex('ffff01000800')+b'moPart_c'
scope={r[0]:r[1:]for r in json.load(open(sys.argv[2]))['rows']}
counts=Counter();comparisons=defaultdict(Counter);rows=[];seen=set()
shift=(-4,-2,2,4)
prior_header={}
for group in ('original','net'):
    d=json.load(lzma.open(S/'EXP2086'/f'{group}.json.xz'))
    prior_header.update({r[0]:r for r in d['rows']})
labels=('beforeNodeWordLE32','historyReleaseLE32','afterNameWord0','afterNameWord1','afterNameWord2','afterNameWord3','afterEmptyCStringWord')
for h,c,rs,history in map(json.loads,sys.stdin):
    assert h in scope and h not in seen
    seen.add(h)
    cc,sel,numbered=scope[h];assert c==cc
    ds={n.split('/')[-1].lower():base64.b64decode(v,validate=True) for i,n,v in rs}
    H={};M={}
    try:H={r[4]:(r[3],r[5],r[6])for r in headers(ds['cmgrhdr2'],c)[0]}
    except (KeyError,AssertionError,IndexError,ValueError,UnicodeError,struct.error):pass
    try:M={r[3]:r[4]for r in manager(ds['cmgr'])}
    except (KeyError,AssertionError,IndexError,ValueError,UnicodeError,struct.error):pass
    active=[k for k,(f,_,_)in H.items()if f]
    exact=(active==[sel] and {i:d[2]for i,d in H.items()}==M)
    counts['files']+=1
    old=prior_header.get(h)
    counts['earlierEmbeddedHeaderChecked']+=bool(old)
    counts['selectorSourceConfirmed']+=exact
    local={};model={}
    for i,n,v in rs:
        match=re.fullmatch(r'(?:Contents/)?Config-(\d+)(-ModelHeader)?',n,re.I)
        if not match:continue
        k=int(match[1]);b=base64.b64decode(v,validate=True)
        if k not in numbered:continue
        if match[2]:
            assert k not in model
            model[k]=(i,sha256(b).hexdigest(),b)
            continue
        if not b.startswith(PART) or len(b)<22:continue
        start=18+U32(b,14)
        if start+4>len(b) or start+4+U32(b,start)!=len(b):continue
        z=b.find(V,18)
        f=cfgroot(b,18,z)
        if f is None:continue
        p,nm=f
        pos=(18,22,p,p+4,p+8,p+12,p+20)
        local[k]=dict(i=i,body=b,words=[U32(b,t)for t in pos],pos=pos,name=nm,z=z,p=p)
    if sel not in local:
        counts['noSelectedBoundedRoot']+=1
        continue
    peers=[k for k in sorted(local)if k!=sel]
    if not peers:
        counts['noBoundedSiblingRoot']+=1
        continue
    counts['withCheckedRootPair']+=1
    src=local[sel]
    for k in peers:
        p=local[k]
        counts['scopePairs']+=1
        counts['independentActiveScopePairs']+=exact
        counts['nameEqual']+=src['name']==p['name']
        counts['releaseEqual']+=src['words'][1]==p['words'][1]
        whole=src['body'][18:src['z']]==p['body'][18:p['z']]
        counts['wholeRootPrefixEqual']+=whole
        counts['exactActiveFlagsDespiteEqualPrefix']+=whole and exact
        counts['sameModelHeaderPhysicalDigest']+=sel in model and k in model and model[sel][1]==model[k][1]
        counts['differentModelHeaderPhysicalDigest']+=sel in model and k in model and model[sel][1]!=model[k][1]
        link={}
        if k in model and sel in model and 'header2' in ds:
            b0=ds['header2'];b1=model[sel][2];b2=model[k][2]
            link['selectedExactHeaderCopy']=b0==b1
            link['siblingExactHeaderCopy']=b0==b2
            try:
                end0,*_=log(b0,c);end1,*_=log(b1,c);end2,*_=log(b2,c)
                link['selectedExactParsedHeaderPrefix']=b0[:end0]==b1[:end1]
                link['siblingExactParsedHeaderPrefix']=b0[:end0]==b2[:end2]
                link['selectedParsedPrefixEqualsSibling']=b1[:end1]==b2[:end2]
                link['headerLogBounds']=[end0,end1,end2]
            except (AssertionError,UnicodeError,IndexError,ValueError,struct.error):pass
        counts.update({nm:int(v)for nm,v in link.items() if isinstance(v,bool)})
        out=[]
        for label,sa,pa,sw,pw in zip(labels,src['pos'],p['pos'],src['words'],p['words'],strict=True):
            b=Counter(rawWordEqual=sw==pw)
            if exact and sel in H and k in H:
                own0,own1=H[sel],H[k]
                for role,q0,q1 in [('numericConfig',sel,k),('activeFlag',own0[0],own1[0]),('ownConfigStamp',own0[1],own1[1])]:
                    b[role+'WrongSibling']=int(sw==q1)+int(pw==q0)
                    b[role+'OwnSingle']=int(sw==q0)+int(pw==q1)
                    b[role+'ExactPair']=int(sw==q0 and pw==q1)
                    b[role+'DistinctExpected']=int(q0!=q1)
                    b[role+'BothWithWrongShift']=sum(U32(src['body'],sa+d)==q0 and U32(p['body'],pa+d)==q1 for d in shift)
            comparisons[label].update(b);out.append(dict(b))
        def pack(t):
            return [t['i'],t['p'],t['z'],sha256(t['body'][18:t['z']]).hexdigest()]
        rows.append([h,c,sel,k,exact,whole,pack(src),pack(p),model[sel][:2] if sel in model else None,model[k][:2] if k in model else None,out,link])
assert seen==scope.keys()
print(json.dumps(dict(counts=counts,comparisons=comparisons,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
