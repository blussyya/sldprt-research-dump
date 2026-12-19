"""Classify later native modifiers without reading private feature names into the output."""
from collections import Counter,defaultdict
from pathlib import Path
import json,re,struct,sys
BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{k}')for k in (183,195)]
from arrays import inputs
from parameters import candidates,features_tag,keyword
BAD=(AssertionError,IndexError,UnicodeError,ValueError,KeyError,struct.error)
CLASS=re.compile(rb'\xff\xff\x01\x00(..)([A-Za-z_][A-Za-z_0-9]{2,67}_c)')

def main(root,maps,source):
    W=defaultdict(set)
    for r in json.load(open(source))['rows']:
        h,i,c,first=r[:4]
        if r[-1] is None:continue
        m=r[-1]
        for idx,face,body,exact,modifier in m['matched']:
            if exact and modifier is not None and modifier!=first:
                W[h,i].add((first,modifier,body))
    counts=Counter();roles=Counter();found=[];xscope=[]
    for f in inputs(root,maps):
        h=f['sha'][:8]; c=f['version']
        if not any(key[0]==h for key in W):continue
        key=next((s for s in f['streams']if s['type']in ('KeyWords','KeyWords__ZLB')),None)
        if key is None:continue
        try: K,_=keyword(key)
        except BAD:continue
        for s in f['streams']:
            i,b=s['id'],s['data'];q=W.pop((h,i),())
            if not q:continue
            nodes=defaultdict(list)
            for a,_,k,n in candidates(b,features_tag(b)):
                if (k,n)in K:nodes[k].append((a,K[k,n]))
            declarations={}
            for m in CLASS.finditer(b):
                if struct.unpack('<H',m[1])[0]!=len(m[2]):continue
                declarations[m.end()]=m[2].decode('ascii')
            for initial,mod,body in sorted(q):
                counts['changedBodyWithExactCachedQuads']+=1
                opts=nodes.get(mod,())
                if len(opts)!=1:
                    counts['noUniqueIndexedLaterModifier']+=1
                    found.append([h,i,c,initial,mod,body,None,None,None])
                    continue
                a,k=opts[0]; prior=nodes.get(initial,())
                counts['indexedLaterModifier']+=1
                counts['afterExtrusion']+=len(prior)==1 and a>prior[0][0]
                lit=declarations.get(a)
                counts['literalFeatureClass']+=lit is not None
                roles[k,lit or 'shortOrOther']+=1
                found.append([h,i,c,initial,mod,body,a,k,lit])
    assert not W
    print(json.dumps(dict(counts=counts,roles=[[*k,v]for k,v in roles.most_common()],rows=sorted(found)),indent=1,sort_keys=True))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
