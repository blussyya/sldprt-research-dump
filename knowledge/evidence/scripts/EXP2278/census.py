from collections import Counter
from pathlib import Path
import hashlib,json,lzma,math,struct,sys

S=Path(sys.argv[1])
ref={}
coarse={}
raw=lzma.decompress((S/'EXP2029/residual.ndjson.xz').read_bytes())
assert hashlib.sha256(raw).hexdigest()==json.loads((S/'EXP2029/counts.json').read_text())['residualSHA256']
for h,i,f,rr in map(json.loads,raw.splitlines()):
    coarse[h,i,f]=[(a,z) for a,z,c,_ in rr if c=='INTERSECTION_DATA.values']
for f in json.load(lzma.open(S/'EXP1689/proof.json.xz'))['frames']:
    key=(f['h'],f['stream'],f['frame'])
    for r in f['records']:
        if not (f['h'].startswith(('a4ecc6f5','c292e7e2')) and r['uvType']==4 and
                r['surfaceOrder'][0][1]=='PLANE' and r['surfaceOrder'][1][1]=='B_SURFACE'):
            continue
        a,z=r['dataRange']; n=sum(max(0,min(z,y)-max(a,x)) for x,y in coarse[key])
        if n:
            ref[(*key,r['curve'])]=(f,r,n)
assert len(ref)==113 and sum(n for f,r,n in ref.values())==12488
prev=json.loads((S/'EXP2084/proof.json').read_text())
old={(*r['key'],r['curve']):r for r in prev['results']}
assert len(old)==113
views=Counter()
unique={}
scopes=[]
for f in json.load(sys.stdin):
    key=tuple(f[k] for k in ('h','stream','frame'))
    for r in f.get('rows',[]):
        k=(*key,r['curve'])
        v=ref.pop(k,None)
        if v is None:
            continue
        src,prior,n=v
        assert [f['streamDigest'],f['expandedDigest']]==[src['streamDigest'],src['expandedDigest']]
        assert [r['support'],r['chart'],r['id'],r['count'],r['data'][:2],r['xyz'][:2]]==[
            prior['surfaceOrder'],prior['chart'],prior['data'],prior['sampleCount'],prior['dataRange'],prior['positionRange']]
        row=[]
        axis=[]
        for a in r['axes']:
            st,end,rawhex=a['knots']
            b=bytes.fromhex(rawhex)
            M=a['mult']; z=a['nKnots']; d=a['degree']; N=a['n']
            K=[w[0] for w in struct.iter_unpack('>d',b)]
            assert len(b)==end-st and 0<d<N and len(K)==len(M)>=z>0
            good=all(math.isfinite(w) and w!=-3.14158e13 for w in K[:z]) and all(x<y for x,y in zip(K[:z],K[1:z]))
            good=good and all(0<m<=d+1 for m in M[:z]) and sum(M[:z])==N+d+1
            assert good
            spareWords=[b[i*8:(i+1)*8] for i in range(z,len(K))]
            labels=[]
            for w,m in zip(spareWords,M[z:],strict=True):
                labels.append('nullZero' if w==bytes.fromhex('c2bc928f996e0000') and m==0 else
                              'numericZero' if abs(struct.unpack('>d',w)[0])==0.0 and m==0 else 'other')
            row.append([d,N,z,len(K),a['periodic'],labels])
            axis.append((d,N))
        state='refused' if 'refused' in old[k] else 'readable'
        views[state]+=1
        views[state+':rational']+=r['rat']
        views[state+':periodic']+=any(a['periodic'] for a in r['axes'])
        views[state+':linearAxes='+str(axis.count((1,2)))]+=1
        for q in row:
            for l in q[-1]:
                views[state+':spare:'+l]+=1
        subkey=(*key,r['nurbs'])
        info=[r['surface'],r['face'],r['rat'],row]
        assert unique.setdefault(subkey,info)==info
        scopes.append([*k,r['nurbs'],state,n])
assert not ref and len(scopes)==113
print(json.dumps(dict(counts=views,scopes=sorted(scopes),surfaces=[[*k,v] for k,v in sorted(unique.items())]),sort_keys=True,separators=(',',':')))
