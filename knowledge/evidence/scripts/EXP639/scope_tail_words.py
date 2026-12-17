"""EXP-639. Match the source ID after the counted words of a swept body scope."""
import hashlib
import json
import lzma
import re
import struct
import sys
from collections import Counter, defaultdict
from bisect import bisect_right
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183,203,268,302,567,630)]
from feature_nodes import inputs, xml, candidates, features_tag
from feature_body_lists import ERR
from component_face_spans import has_face_prefix
from topology_naming_rows import naming
from standalone_topology_prefixes import short

WALKED = 25000


def words(b,k,lower):
    for n in range(1,129):
        a=k-4*(n+1)
        if a<lower:
            break
        if struct.unpack_from('<I',b,a)[0]!=n:
            continue
        values=struct.unpack_from(f'<{n}I',b,a+4)
        if all(100<=v<=1000000 for v in values) and len(set(values))==n:
            yield a,n


def witnesses(b,p,end,ident):
    pattern=struct.pack('<I',ident)
    low=p+54
    for m in re.finditer(re.escape(pattern),b[low:min(p+WALKED,end)]):
        k=m.start()+low
        if k+68>end:
            continue
        u,v,one,flag,last=struct.unpack_from('<IIIHH',b,k+4)
        if one!=1 or flag not in (0,1) or not 1<=last<=16:
            continue
        chooser,n=struct.unpack_from('<2H',b,k+20)
        if not short(chooser) or n!=2 or not has_face_prefix(b,k+24):
            continue
        if b[k+24:k+26]!=b[p-2:p]:
            continue
        opts=list(words(b,k,low))
        if len(opts)==1:
            a,size=opts[0]
            yield a,k,u,v,size,last,flag


def main(root,maps,scopes,dest):
    target=defaultdict(set)
    for d,i,spans in json.loads(lzma.decompress(scopes.read_bytes())):
        p=next(a for a,_,kind in spans if kind=='namingShortTag')-38
        target[d,i].add(p)
    counts=Counter()
    by=defaultdict(Counter)
    rows=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        streams={s['type']:s for s in f['streams']}
        key=streams.get('KeyWords') or streams.get('KeyWords__ZLB')
        if not key:
            continue
        names={(int(k.get('id')),k.get('Name')) for k in xml(key) if k.get('id') and k.get('Name')}
        for s in f['streams']:
            i,b=s['id'],s['data']
            if not (scoped:=target.pop((d,i),None)):
                continue
            try:
                ns=[(a,k) for a,_,k,n in candidates(b,features_tag(b)) if (k,n) in names]
            except ERR:
                by[code]['indexUnreadable']+=1
                continue
            ends=[a for a,_ in ns]
            for p in sorted(scoped):
                c=by[code]
                c['confirmedScopes']+=1
                ref=naming(b,p+38)
                j=bisect_right(ends,p)-1
                if not ref or j<1 or not any(k==ref[-2] for _,k in ns[:j]):
                    continue
                end=ends[j+1] if j+1<len(ends) else len(b)
                ident=ref[-2]
                found=list(witnesses(b,p,end,ident))
                c['noTailMatch']+=not found
                c['multipleTailMatches']+=len(found)>1
                if len(found)!=1:
                    continue
                a,k,u,v,n,last,flag=found[0]
                c['previousSourceIdRepeated']+=1
                c['earlierScopeWords']+=n
                c['atLeastTwoScopeWords']+=n>1
                c['maxScopeWords']=max(c['maxScopeWords'],n)
                c['twoTrailingZeroWords']+=u==v==0
                c['lastWordOtherThanOne']+=last!=1
                c['flagZero']+=flag==0
                c['idShiftMinusTwo']+=int.from_bytes(b[k-2:k+2],'little')==ident
                c['idShiftPlusTwo']+=int.from_bytes(b[k+2:k+6],'little')==ident
                c['followingShortFirstReferenceMatchesTag']+=1
                fields=[[a,a+4,'wordCount'],[a+4,k,'scopeWordsUnknown'],
                        [k,k+4,'earlierSourceFeatureId'],[k+4,k+12,'followingWordsUnknown'],
                        [k+12,k+20,'separatorUnknown'],[k+20,k+22,'chooserShortTag'],
                        [k+22,k+24,'chooserLeadingTwo']]
                rows.append([d,i,fields])
    assert not target
    for c in by.values():
        counts.update({k:v for k,v in c.items() if k!='maxScopeWords'})
    counts['maxScopeWords']=max((c['maxScopeWords'] for c in by.values()),default=0)
    raw=json.dumps(sorted(rows),separators=(',',':')).encode()
    dest.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=counts,byCode=by,rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
