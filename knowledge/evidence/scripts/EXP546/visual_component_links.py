"""EXP-546. Read component feature links after display-state attribute headers."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,199,203,368,370)]
from arrays import inputs,u16
from feature_nodes import candidates,features_tag,clock,body
from visual_state_keys import views,declaration
from source_refs import body_width
from root_visual_component import STATE

FEATURE=declaration('moCompFeature_c')
HEAD=struct.pack('<5I',1,1,6,1,0)
TERM=struct.pack('<3I',1,1,2)
E=(AssertionError,IndexError,ValueError,UnicodeError,struct.error)


def marker(raw,w):
    return len(raw)==w and raw[:35]==bytes(35) and (w==43 or raw[43:59]==b'\xff'*16)


def report(root,maps):
    by=defaultdict(Counter)
    out=[]
    for f in inputs(root,maps):
        d,c=f['sha'][:8],f['version']
        if c<4700:
            continue
        w=body_width(c)
        related=defaultdict(set)
        elsewhere=defaultdict(list)
        for s in f['streams']:
            fam=s['type']
            if fam=='Config-N':
                elsewhere[fam].append(s['data'])
            if fam!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            elsewhere[fam].append(b)
            try:
                r=list(candidates(b,features_tag(b)))
            except E:
                continue
            for (_,p,ident,_),stop in zip(r,[x[0] for x in r[1:]]+[len(b)]):
                ts=related[ident]
                # The clock is after the second feature string, not the candidate's name.
                try:
                    a,_=body(b,p,stop,c)
                except E:
                    continue
                if a:
                    ts.add(clock(b,a[2]+46))
        for s in f['streams']:
            i,k=s['id'],s['type']
            for j,b in views(s):
                g=by[k,c]
                for m in re.finditer(re.escape(STATE+HEAD+FEATURE),b):
                    a,x=m.span()
                    p=x+2+w
                    g['literalCandidates']+=1
                    if p+20>len(b) or b[p+8:p+20]!=TERM or not marker(b[x+2:p],w):
                        continue
                    v,t=struct.unpack_from('<II',b,p)
                    g['literalLinks']+=1
                    one,shifted=v in related,(v+1) in related
                    g['literalIdFound']+=one
                    g['literalIdPlusOneFound']+=shifted
                    g['literalClockAvailable']+=bool(related.get(v))
                    g['literalFeatureClockExact']+=t in related.get(v,())
                    out.append([d,i,j,c,k,a,x-len(FEATURE),x,x+2,p,p+20,'literal',one])
                    tag=struct.pack('<H',u16(b,x))
                    for n in re.finditer(re.escape(tag),b[p+20:]):
                        q=n.start()+p+20
                        r=q+2+w
                        if q<2 or r+20>len(b) or b[r+8:r+20]!=TERM or not 0x8000<=u16(b,q-2)<0xffff:
                            continue
                        g['shortMarkers']+=1
                        if not marker(b[q+2:r],w):
                            continue
                        v,t=struct.unpack_from('<II',b,r)
                        one,shifted=v in related,(v+1) in related
                        g['shortLinks']+=1
                        g['shortIdFound']+=one
                        g['shortIdPlusOneFound']+=shifted
                        g['shortClockAvailable']+=bool(related.get(v))
                        g['shortFeatureClockExact']+=t in related.get(v,())
                        g['shortTermShifted']+=b[r+6:r+18]==TERM
                        exact=struct.pack('<II',v,t)
                        alternative=struct.pack('<II',v+1,t)
                        for fam,records in elsewhere.items():
                            g['shortPairElsewhere'+fam]+=any(exact in b0 for b0 in records)
                            g['shortPairElsewhereShifted'+fam]+=any(alternative in b0 for b0 in records)
                        out.append([d,i,j,c,k,None,q-2,q,q+2,r,r+20,'short',one])
    out.sort(key=lambda r:(r[0],r[1],-1 if r[2] is None else r[2],r[6]))
    return dict(totals=sum(by.values(),Counter()),counts=[[list(k),v] for k,v in sorted(by.items()) if v],rows=out)


if __name__=='__main__':
    print(json.dumps(report(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
