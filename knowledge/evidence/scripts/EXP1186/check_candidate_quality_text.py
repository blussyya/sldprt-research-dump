"""Keep text and numeric-looking byte positions separate."""
from collections import Counter,defaultdict
import json
import re
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,191)]
from arrays import inputs
from manager import string
M=re.compile(rb'\xff\xfe\xff')
BAD=(AssertionError,IndexError,UnicodeError,ValueError,struct.error)

def literal(label):
    return struct.pack('<3H',65535,1,len(label))+label.encode()

def contained(b,p,w):
    matches=[]
    for hit in M.finditer(b,max(p-512,0),p):
        q=hit.start()
        try:
            end,text=string(b,q)
        except BAD:
            continue
        body=end-2*len(text)
        if text and text.isprintable() and body<=p and p+w<=end and (p-body)%2==0:
            matches.append([q,body,end])
    return matches

def main(root,maps,scope):
    Q=defaultdict(list)
    for row in json.loads(scope.read_text())['cases']:
        if row['source'] is None:continue
        name=row['partition'].removesuffix('-Partition')
        d=row['source']['diagonalMetres']
        L=[(lo,hi)for m,n,lo,hi in row['intervals']if m==1 and n in (12,24) and lo+1e-15<hi]
        if L:Q[row['part']].append((name,d,L))
    W=(('moVisualProperties_c',265),('moPart_c',87),('moHeader_c',67))
    C=defaultdict(Counter)
    R=[]
    for f in inputs(root,maps):
        h=f['sha'][:8]
        cfg={s['name']:s for s in f['streams']if s['type']=='Config-N'}
        for name,diag,limits in Q.pop(h,[]):
            s=cfg.get(name)
            if s is None:continue
            b=s['data']
            for label,off in W:
                hits=list(re.finditer(re.escape(literal(label)),b))
                if len(hits)!=1:continue
                p=hits[0].end()+off
                if p+2>len(b):continue
                q=struct.unpack_from('<H',b,p)[0]
                if not 1<=q<=105:continue
                x=.1*diag/(6+1.6*q)
                z=contained(b,p,2)
                k=f'{label}+{off}'
                C[k]['compared']+=1
                C[k]['isText']+=len(z)==1
                good=any(lo<=x<hi for lo,hi in limits)
                C[k]['fits']+=good
                C[k]['fitsInKnownString']+=good and len(z)==1
                C[k]['heldoutFit']+=good and int(h[:2],16)%4==0
                C[k]['heldoutFitInKnownString']+=good and len(z)==1 and int(h[:2],16)%4==0
                R.append([h,s['id'],f['version'],p,k,q,len(z),good])
    assert not Q
    print(json.dumps(dict(counts=C,rows=sorted(R)),indent=1,sort_keys=True))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
