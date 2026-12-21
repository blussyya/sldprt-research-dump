from hashlib import sha256
import json,lzma,sys
p=json.load(open(sys.argv[1])); prior=json.load(open(sys.argv[2]))
f,=prior
assert f['h'].startswith('3c4752f1') and f['stream']==f['frame']==0
s,= [r for r in f['side'] if r['intersection']==1881]
assert s['order'][1][-1]==1139 and s['uv']==[63956,64052] and s['samples']==6
r,= [r for r in p['records'] if r[0]==1881]
matched=[m for m in r[-1] if m[:2]==[2,0]]
assert {m[3]for m in matched}=={'angleRawDot','angleAffine','angleOrthogonal'} and len(matched)==3
assert all(m[2]=='own' and m[4:]==[1,0,'strict',0,False,63988] for m in matched)
assert len([m for m in r[-1] if m[:2]==[2,1] and m[2]=='own' and m[3].startswith('axial')])==3
a,b=63988,63996
body=lzma.open(sys.argv[3]).read()
assert sha256(body).hexdigest()=='929abfa569d6e0e809d6fa89721fc6038cf41e81159d9fb20e5e233ec968a9b7'
ledger=list(map(json.loads,body.splitlines()))
assert len(ledger)==289 and sum(z-x for *_,ll in ledger for x,z,*_ in ll)==89790
ranges,=[rr for h,i,j,rr in ledger if h==f['h'] and i==j==0]
hit,=[r for r in ranges if r[0]<b and a<r[1]]
assert hit[0]<=a<b<=hit[1] and hit[2:]==['INTERSECTION_DATA.values','f']
print(json.dumps([[f['h'][:8],0,0,[[a,b,'intersectionData.sampledSupport1Component0BE64',1929,'plain']]]],separators=(',',':')))
