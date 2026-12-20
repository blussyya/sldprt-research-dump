from collections import Counter, defaultdict
import json
import lzma
import sys

orig,net=map(json.loads,open(sys.argv[1]))
proof=json.load(lzma.open(sys.argv[2]))
frames={(f['h'],f['stream'],f['frame']):f for f in proof['frames']}
claims=defaultdict(list)
for h,cfg,code,s,f,sd,ed,c,ch,d,torus,slot,row,axis,sign,turn,off,*_ in orig['rows']:
    k=h,s,f
    fr=frames[k]
    assert (cfg,code,sd,ed)==(fr['config'],fr['code'],fr['streamDigest'],fr['expandedDigest'])
    r=next(r for r in fr['records'] if r['curve']==c)
    assert axis in (0,1) and sign==1 and turn in (0,1)
    assert (r['chart'],r['data'],r['uvType'],r['surfaceOrder'][slot])==(ch,d,4,[torus,'TORUS'])
    assert 0<=row<r['sampleCount'] and off==r['dataRange'][0]+32*row+16*slot+8*axis
    assert off+8<=r['dataRange'][1]<=fr['bytes']
    role=('Azimuth','MeridianAngle')[axis]
    claims[k].append([off,off+8,'intersectionData.roundedLiteralTorusSample'+role+'RadiansBE64',1751,'plain'])
for rs in claims.values():
    rs.sort()
    assert all(a[1]<=b[0] for a,b in zip(rs,rs[1:]))
print(json.dumps([[*k,r] for k,r in sorted(claims.items())],separators=(',',':')))
