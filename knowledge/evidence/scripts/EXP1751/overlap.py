"""Keep prior sample position witnesses separate from torus companion words."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

p,q=map(Path,sys.argv[1:3])
original,net=map(json.loads,p.read_text().splitlines())
def load(path):
    return json.loads(lzma.decompress(path.read_bytes()))


def frame_key(f):
    return f['h'],f['stream'],f['frame']


p1689=load(q/'EXP1689/proof.json.xz')
curves={(*frame_key(f),r['curve']):r for f in p1689['frames'] for r in f['records']}
p1745=load(q/'EXP1745/proof.json.xz')
splines=defaultdict(list)
for h,i,j,c,ch,d,surface,slot,row,a,b,*_ in p1745['rows']:
    splines[h,i,j].append((a,b))
proof={}
for n,subset in [('original',original),('net',net)]:
    q1744=q/'EXP1744'/f'{n}-proof.json.xz'
    prev={frame_key(f):f for f in load(q1744)['frames']}
    counts=Counter()
    for h,cfg,code,i,j,sd,ed,c,ch,d,torus,slot,row,axis,sign,turn,a,*_ in subset['rows']:
        k=h,i,j
        f=prev[k]
        assert (sd,ed,cfg,code)==(f['streamDigest'],f['expandedDigest'],f['config'],f['code'])
        uv=[(x,y) for cc,cht,dt,sl,r,x,y,kind,role in f['claims'] if role!='position']
        assert all(a+8<=x or y<=a for x,y in uv)
        counts['disjoint EXP1744 companion octets']+=8
        if n=='original':
            assert all(a+8<=x or y<=a for x,y in splines[k])
            v=curves[h,i,j,c]
            assert (ch,d)==(v['chart'],v['data'])
            counts['disjoint EXP1745 companion octets']+=8
            pos=v['positionRange'][0]+24*row
            exact=row in v['positionRowsWithWitness']
            rounded=any(cc==c and x==pos and y==pos+24 and role=='position' for cc,cht,dt,sl,r,x,y,kind,role in f['claims'])
            counts[f'chart position exact {int(exact)} projection {int(rounded)}']+=1
    proof[n]={'counts':counts,'EXP1744ProofSHA256':sha256(q1744.read_bytes()).hexdigest()}
print(json.dumps(proof,sort_keys=True,separators=(',',':')))
