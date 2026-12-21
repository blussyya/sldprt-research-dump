from collections import Counter,defaultdict
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json,lzma,struct,sys

S=Path(sys.argv[1])
old=json.load(lzma.open(S/'EXP1689/proof.json.xz'))['frames']
prior={(v['h'],v['stream'],v['frame']):v for v in old}
res={}
for line in lzma.open(S/'EXP1977/residual.ndjson.xz','rt'):
    h,s,f,r=json.loads(line)
    res[h,s,f]=set(x for a,z,k,_ in r if k=='INTERSECTION_DATA.values' for x in range(a,z))
m=json.load(open(S/'EXP1774/proof.json'))
roots={}
for h,s,f,c,ch,d,n,cert,added in m['records']:
    for j,w in cert:
        assert [x[0] for x in w]==[0,1,2,3]
        roots[h,s,f,c,j]=[ch,d,[x[1] for x in w]]
assert m['counts']['qualifiedRecords']==68
p=json.load(open(S/'EXP1981/original-verified.json'))
net=json.load(open(S/'EXP1985/certified.json'))
assert len(net['angularWitnesses'])==6
expectedPresence={tuple(x[:3]):x[3] for x in p['occupancy']}
NULL=bytes.fromhex('c2bc928f996e0000')
def words(x):return tuple(x[i:i+8] for i in range(0,len(x),8))
def val(x):return struct.unpack('>d',x)[0]
def valid(x):
    from math import isfinite
    return x!=NULL and val(x)!=0 and isfinite(val(x))
def mask(seq):
    return ''.join('0' if x==NULL else '1' for x in seq)
cnt=Counter(); census=Counter(); seen=Counter(); per=defaultdict(Counter); examples={}; digest=sha256()
allhits=[]
for f in json.load(sys.stdin):
    k=f['h'],f['stream'],f['frame']; origin=prior.pop(k)
    assert origin['streamDigest']==f['streamDigest'] and origin['expandedDigest']==f['expandedDigest']
    P={c['curve']:c for c in origin['records']}
    dataOwners=Counter(z['dataId'] for z in f['curves']); chartOwners=Counter(z['chartId'] for z in f['curves'])
    groups=defaultdict(list); weak=defaultdict(set); phased=defaultdict(list)
    for r in f['curves']:
        q=P.pop(r['id'])
        assert [q['chart'],q['data'],q['uvType'],q['sampleCount'],q['surfaceOrder'],q['dataRange'],q['positionRange']]==[
            r['chartId'],r['dataId'],r['kind'],r['count'],r['support'],r['data'][:2],r['chart'][:2]]
        assert dataOwners[r['dataId']]==chartOwners[r['chartId']]==1
        width=4 if r['kind']==4 else 2
        n=r['count']; extra=q['extraTupleCount']
        a,z,hexword=r['data']; whole=bytes.fromhex(hexword)
        assert z-a==len(whole)==8*width*(n+extra)
        w=words(whole);points=words(bytes.fromhex(r['chart'][2]))
        assert len(points)==3*n
        seen.update((r['kind'],'row' if j<n else 'extra',mask(w[width*j:width*(j+1)])) for j in range(n+extra))
        support=tuple((x,t) for x,t in r['support'])
        census[(f['code'],r['kind'],width,extra,*(v for _,v in support))]+=1
        coarseWords=sum(all(p in res[k] for p in range(a+8*i,a+8*i+8))for i in range(len(w)))
        ordinaryCoarse=sum(all(p in res[k] for p in range(a+8*i,a+8*i+8))for i in range(width*n))
        cnt['coarseWordsInChartRows']+=ordinaryCoarse
        cnt['coarseWordsInExtraTuples']+=coarseWords-ordinaryCoarse
        if coarseWords:cnt['recordsWithCoarseWords']+=1
        if extra:
            cnt['extraTuplesSeparate']+=extra
        for size in (4,8):
            mRows=size//width
            assert size%width==0
            for x in range(max(0,n*width-size+1)):
                if x%width:
                    off=w[x:x+size]
                    if all(map(valid,off)) and len(set(off))>=3:
                        phased[r['kind'],size,off].append([r['id'],support,x])
            for j in range(0,n-mRows+1):
                start=j*width
                raw=w[start:start+size]
                coarse=sum(all(p in res[k] for p in range(a+8*i,a+8*i+8))for i in range(start,start+size))
                identities=[(*k[:1],k[1],k[2],r['id'],j+i)for i in range(mRows)]
                ids=[(h[:8],s0,t,c,u) for h,s0,t,c,u in identities]
                rooted=bool(width==4 and not extra and all(x in roots for x in ids))
                for x in ids:
                    if x in roots:
                        assert roots[x][:2]==[r['chartId'],r['dataId']]
                if rooted:
                    cnt[f'rootedWindows:{size}']+=1
                    rawpos=8*start; seq=b''.join(raw)
                    assert whole[rawpos:rawpos+len(seq)]==seq
                    cnt['rootedUnshiftedControl']+=1
                    for shift in [-16,-8,-4,-2,2,4,8,16]:
                        i=rawpos+shift
                        if 0<=i<=len(whole)-len(seq):
                            cnt['rootedDisplacedTrials']+=1
                            if whole[i:i+len(seq)]==seq:cnt['rootedDisplacedEqual']+=1
                cnt[f'windows:{size}']+=1
                if not all(map(valid,raw)) or len(set(raw))<3:
                    cnt[f'withheldSentinelZeroOrLowEntropy:{size}']+=1
                    weak[r['kind'],size,raw].add(r['id'])
                    continue
                p0=points[3*j:3*(j+mRows)]
                l={'r':r['id'],'ch':r['chartId'],'data':r['dataId'],'j':j,'a':a+8*start,'coarse':coarse,
                   'support':support,'xyz':p0,'rooted':rooted,'raw':whole,'start':8*start}
                groups[r['kind'],size,raw].append(l)
    assert not P
    for (code,size,_),owners in weak.items():
        if len(owners)>1:cnt[f'withheldCrossRecordRepeatGroup:{size}']+=1
    for (code,size,raw),uses in groups.items():
        controls=phased[code,size,raw]
        for v in uses:
            for c in controls:
                if v['r']!=c[0]:
                    cnt[f'wrongPhaseRepeat:{size}']+=1
                    if v['support']==c[1]:cnt[f'wrongPhaseSameSupport:{size}']+=1
        if len(uses)<2:continue
        for v,w in combinations(uses,2):
            if v['r']==w['r']:continue
            c=v['support']==w['support']
            d=v['xyz']==w['xyz']
            e=v['rooted'] or w['rooted']
            coarse=bool(v['coarse'] or w['coarse'])
            rank=(code,size,c,d,e,coarse)
            per[rank]['pairs']+=1
            countsOther=f'copies:{size}';cnt[countsOther]+=1
            if c and e and coarse:cnt[f'coarseSameOrderedSupportRooted:{size}']+=1
            if not c and e:cnt[f'wrongSupportExactWords:{size}']+=1
            if c and e and d and coarse:
                cnt[f'fullJoin:{size}']+=1
            r0=[]
            for a,b in [(v,w),(w,v)]:
                seq=b''.join(raw)
                for shift in [-4,-2,2,4,-8,8,-16,16]:
                    s0=b['start']+shift
                    if 0<=s0<=len(b['raw'])-len(seq):
                        r0.append([a['r'],b['r'],shift,b['raw'][s0:s0+len(seq)]==seq])
            item=[*k,f['config'],f['code'],code,size,*([[q[x] for x in ['r','ch','data','j','a','support','rooted','coarse']] for q in [v,w]]),d,r0]
            digest.update((json.dumps(item,separators=(',',':'))+'\n').encode())
            examples.setdefault(':'.join(map(str,rank)),item)
            if c and e and coarse:allhits.append(item)
assert not prior and seen==expectedPresence
assert cnt['coarseWordsInChartRows']+cnt['coarseWordsInExtraTuples']==8866
out=dict(counts=cnt,rowFamilies=[[list(k),v]for k,v in sorted(census.items())],
         pairClass=[[list(k),dict(v)]for k,v in sorted(per.items())],
         presenceReplay=[[list(k),v]for k,v in sorted(seen.items())],
         examples=examples,rootedSameSupportCoarse=allhits,
         independentNetPartialControls=len(net['angularWitnesses']),joinDigest=digest.hexdigest())
print(json.dumps(out,separators=(',',':'),sort_keys=True))
