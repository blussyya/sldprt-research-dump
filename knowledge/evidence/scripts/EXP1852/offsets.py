from pathlib import Path
import json,lzma,sys
S=Path(sys.argv[1])
def plain(n,f):return json.loads((S/n/f).read_bytes())
def packed(n,f):return json.loads(lzma.open(S/n/f).read())
sources={(f['h'],f['stream'],f['frame']):f for f in packed('EXP1689','proof.json.xz')['frames']}
splines=packed('EXP1745','proof.json.xz')['rows']
projection=packed('EXP1744','original-proof.json.xz')['frames']
torus=plain('EXP1751','delta.json')
whole=plain('EXP1774','proof.json')['records']
remainder=plain('EXP1778','proof.json')['records']
cells={tuple(row[:7]):row[-4] for row in packed('EXP1837','proof.json.xz')['rows']}
res=[]
for row in json.load(open(sys.argv[2]))['rows']:
    h,i,j,c,s,slot,n,p,x,mode,out,controls,reverse,in_scope=row
    if out not in ('exact','rounded') or controls!=['ordered'] or reverse or not in_scope:continue
    f=sources[h,i,j];r,=(q for q in f['records'] if q['curve']==c)
    assert r['surfaceOrder'][slot]==[s,'B_SURFACE'] and r['uvType']==4 and n<r['sampleCount']
    assert p==r['dataRange'][0]+n*32+slot*16+8 and x==r['positionRange'][0]+24*n
    assert not any((g['h'],g['stream'],g['frame'])==(h,i,j) and any(z[5]<p+8 and p<z[6] for z in g['claims']) for g in projection)
    assert not any((a,i0,j0)==(h[:8],i,j) and any(z[0]<p+8 and p<z[1] for z in spans) for a,i0,j0,spans in torus)
    structural=any(tuple(z[:4])==(h[:8],i,j,c) for z in whole)
    assert not any(tuple(z[:4])==(h[:8],i,j,c) and z[6]==slot for z in remainder)
    preserved=any(q[:3]==[h,i,j] and q[9]<=p<p+8<=q[10] for q in splines)
    res.append([h,i,j,c,r['chart'],r['data'],slot,n,p,p+8,x,f['streamDigest'],f['expandedDigest'],1745 if preserved else 1774 if structural else None,cells[tuple(row[:7])]])
assert sorted(r[-2] or 0 for r in res)==[0,0,0,1745,1745,1745]
assert all(r[-1]=='excluded' for r in res if r[-2] is None)
print(json.dumps(res,separators=(',',':')))
