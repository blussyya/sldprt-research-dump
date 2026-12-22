from collections import Counter, defaultdict
from pathlib import Path
from hashlib import sha256
import base64
import gzip
import json
import lzma
import re
import struct
import sys

sys.dont_write_bytecode = True
S, rank = map(Path, sys.argv[1:3])
mode = sys.argv[3]
keys = {('copiedNamingLink.savedSecond','parameterRelease.savedRelease'):'release',
        ('checkedCopiedName.nativeWord7','parameterRelease.savedRelease'):'nativeRelease',
        ('copiedNamingLink.savedSecond','feature.name'):'namedFeature'}
K = {'Chamfer_c','Fillet_c','moRefPoint_c','moMirrorSolid_c','moRevolution_c'}
ranks = defaultdict(list)
counts = defaultdict(Counter)
for h,i,code,a,z,k,l,size,role in json.loads(rank.read_bytes())['rows']:
    kind = keys.get((k,l)) if role=='Config-N-ResolvedFeatures' else None
    if not kind: continue
    ranks[h,i].append((code,a,z,size,kind))
    counts[kind].update({'windows':1,'bytes':z-a})
if mode == 'scope':
    print(json.dumps({'rows':sorted(ranks)},separators=(',',':')))
    raise SystemExit
assert mode in ('original','net')
scope = set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
if mode == 'net':
    ranks.clear()
    counts.clear()
ix = defaultdict(dict)
for h,i,a,z,_,_,_,end,ident,*_ in json.load(gzip.open(S/'EXP203/ranges.json.gz')):
    assert a not in ix[h,i]
    ix[h,i][a] = (z,ident,end)
sys.path.insert(0,str(S/'EXP203'))
from feature_nodes import body, features_tag, candidates

lit = re.compile(rb'\xff\xff\x01\x00([\x02-\x64])\x00([A-Za-z_][A-Za-z_0-9]+)')
shifts = (-4,-2,2,4)

def decls(b,a,z):
    for m in lit.finditer(b,a,z):
        w=m[1][0]; p=m.start(); q=p+6+w
        if q<=z and len(m[2])>=w:
            yield p,q,b[p+6:q].decode('ascii')

def right(b,p,code,tag):
    if tag is None or p<0: return None
    try:
        first=next(candidates(b[p:p+32768],tag),None)
        if not first or first[0]!=0:return None
        _,z,ident,_=first
        y,_=body(b,p+z,len(b),code)
        return [p+z,ident,y[3]] if y else None
    except (AssertionError,UnicodeError,IndexError,struct.error,ValueError):
        return None

results=[]
for h,code,rows in map(json.loads,sys.stdin):
    if mode=='net' and h in scope:continue
    for i,_,value in rows:
        b=base64.b64decode(value)
        try:
            tag=features_tag(b)
            assert 0x8000<tag<0xffff
        except (AssertionError,struct.error):
            tag=None
        if mode=='net':
            counts['net']['streams']+=1
            windows=[(code,0,len(b),len(b),'net')]
        else:
            windows=ranks.pop((h,i),[])
        for c,a,z,size,k in windows:
            assert c==code and len(b)==size
            for p,q,cl in decls(b,a,z):
                counts[k]['literalAnyClass']+=1
                if mode=='net' and cl not in K: continue
                d=z if mode=='original' else q
                if mode=='net': counts[k]['literalTargetClass']+=1
                if q != d or cl not in K:
                    if mode=='original':results.append([h,i,c,a,z,p,q,cl,'interior',None]);continue
                    raise AssertionError('wrong Net fence')
                counts[k]['literalAtTargetFence']+=1
                F=right(b,d,c,tag)
                clShift=sum(b[p+j:q+j]==b[p:q] for j in shifts)
                nextShift=sum(right(b,d+j,c,tag) is not None for j in shifts)
                ck=ix[h,i].get(d) if mode=='original' else None
                status='accepted' if F and not clShift and not nextShift and (mode=='net' or ck and list(ck)==F) else 'withheld'
                counts[k][status]+=1
                if F: counts[k]['guardedBody']+=1
                if ck: counts[k]['independentIndexedName']+=1
                if mode=='net' and status!='accepted':continue
                results.append([h,i,c,a,z,p,q,cl,status,[F,clShift,nextShift,ck]])
assert not ranks
counts['acceptedByClass']=dict(Counter(r[7] for r in results if r[8]=='accepted'))
print(json.dumps(dict(counts=counts,rows=sorted(results)),sort_keys=True,separators=(',',':')))
