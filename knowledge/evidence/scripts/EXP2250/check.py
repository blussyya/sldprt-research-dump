import base64, json, math, re, struct, sys
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

s,rank,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
b=rank.read_bytes()
ledger=json.loads((s/'EXP2249/ledger.json').read_bytes())
assert sha256(b).hexdigest()==ledger['rankSHA256']
R=[]
for row in json.loads(b)['rows']:
    h,i,c,a,z,l,r,n,k=row
    if k=='Config-N-ResolvedFeatures' and (l,r)==('shortFeatureBoxTransition.localTagsAndWordsUnknown','shortFeatureBox.saveCodeCopy'):
        R.append(row)
assert len(R)==183 and sum(r[4]-r[3] for r in R)==24356
known=defaultdict(list)
for h,i,j,W in json.loads((s/'EXP2181/delta-and-ledger.json').read_bytes())['delta']:
    assert j is None
    known[h[:8],i].extend((x,y) for x,y,*_ in W)
for n in (2186,2194,2198,2215,2236,2243):
    for h,i,x,y,*_ in json.loads((s/f'EXP{n}/proposal.json').read_bytes()):
        known[h[:8],i].append((x,y))
assert all(z<=x or y<=a for h,i,c,a,z,*_ in R for x,y in known[h[:8],i])
if mode=='scope':
    print(json.dumps(dict(rows=R),separators=(',',':')))
    sys.exit()
W=defaultdict(list)
for h,i,c,a,z,l,r,n,k in R: W[h,i].append((c,a,z,n))
original={h for h,*_ in json.loads(b)['rows']}
stats=Counter()
out=[]
F=bytes.fromhex('7dc39425ad49b254')*2
H=lambda b,p:struct.unpack_from('<H',b,p)[0]
I=lambda b,p:struct.unpack_from('<I',b,p)[0]
short=lambda x:0x8000<=x<0xffff

def packed(b,p,limit,count_change=0):
    if not 0<=p<=limit-50 or not short(H(b,p)) or (I(b,p+2),I(b,p+6),I(b,p+15))!=(1,0,3):
        return
    n=I(b,p+10)+count_change
    q=p+38+2*n
    if not 2<=n<=40 or q+10>limit or b[p+22:p+38]!=F or any(b[q:q+10]):
        return
    row=struct.unpack_from('<'+'H'*n,b,p+38)
    nonzero=[k for k in row if k]
    if row[0] or len(nonzero)<2 or nonzero!=sorted(set(nonzero)) or any(k>=32768 for k in nonzero):
        return
    return q+10,n

def lead(b,a):
    if a<28 or a>len(b):return False
    a-=28
    w,flag,c=struct.unpack_from('<III',b,a)
    x,y,t,u,v,m,k,pad=struct.unpack_from('<8H',b,a+12)
    return w==c and 0<w&65535 and w>>16==1 and flag==1 and (x,y,t,v,k,pad)==(0,1,1,2,1,0) and short(u) and short(m)

def box(b,p,c):
    if p<0 or p+68>len(b):return False
    if I(b,p)!=c or b[p+4:p+16]!=bytes(10)+bytes((1,0)) or not 0x8001<=H(b,p+16)<0xffff or I(b,p+18)!=1 or any(b[p+54:p+68]):
        return False
    v=struct.unpack_from('<4d',b,p+22)
    return all(math.isfinite(x) and abs(x)<100 for x in v) and v[-1]>=1e-9

for h,c,rs,latest,previous in map(json.loads,sys.stdin):
    if mode=='net' and h in original:continue
    for i,n,v in rs:
        assert re.fullmatch(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures',n,re.I)
        b=base64.b64decode(v)
        if mode=='original':
            cand=W.pop((h,i),[])
        else:
            cand=[]
            for m in re.finditer(re.escape(F),b):
                a=m.start()-16
                if not lead(b,a) or not box(b,a-96,c):continue
                stats['netBothLeftGuards']+=1
                first=packed(b,a-6,len(b))
                if first is None:continue
                second=packed(b,first[0]+12,len(b))
                if second is not None and box(b,second[0],c):cand.append((c,a,second[0],len(b)))
        for cc,a,z,n in cand:
            assert cc==c and n==len(b)
            stats['windows']+=1
            stats['outsideBytes']+=z-a
            if not (lead(b,a) and box(b,a-96,c) and box(b,z,c)):
                stats['guardRefusal']+=1
                continue
            first=packed(b,a-6,z)
            if first is None:
                stats['firstListRefusal']+=1;continue
            p,n0=first
            second=packed(b,p+12,z)
            if second is None or second[0]!=z:
                stats['secondListRefusal']+=1;continue
            stats['bothLists']+=1
            if any(b[p+2:p+12]):
                stats['bridgeTailRefusal']+=1;continue
            observed=H(b,p)
            stats['savedReleaseExact']+=observed==c
            stats['latestHistoryExact']+=observed==latest
            stats['latestHistoryMissing']+=latest is None
            stats['differentPriorHistoryCodes']+=len(set(previous)-{c})
            stats['differentPriorMatches']+=observed in (set(previous)-{c})
            if observed!=c:stats['differentRelease']+=1
            shifts=[d for d in (-4,-2,2,4) if H(b,p+d)==c]
            stats['shiftedSameRelease']+=len(shifts)
            guard_shifts=[d for d in (-4,-2,2,4) if packed(b,p+12+d,z) is not None and packed(b,p+12+d,z)[0]==z]
            stats['shiftedCompleteSecond']+=len(guard_shifts)
            count_control=[]
            for d in (-2,-1,1,2):
                f=packed(b,a-6,z,d)
                t=packed(b,f[0]+12,z) if f else None
                if t and t[0]==z:count_control.append([0,d])
                t=packed(b,p+12,z,d)
                if t and t[0]==z:count_control.append([1,d])
            stats['changedCountComplete']+=len(count_control)
            row=(h,i,c,a,z,p,n0,second[1],sha256(b).hexdigest(),observed==c,shifts,guard_shifts,count_control,observed==latest)
            out.append(row)
if mode=='original': assert not W
print(json.dumps(dict(counts=stats,rows=sorted(out)),sort_keys=True,separators=(',',':')))
