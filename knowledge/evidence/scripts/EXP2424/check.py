from collections import Counter,defaultdict
from fractions import Fraction as Q
from pathlib import Path
import json,struct,sys

S=Path(sys.argv[1])
E=S/'EXP2419/check.py'
text=E.read_text()
mark="model=json.loads((S/'EXP2413/proof.json').read_bytes())"
assert text.count(mark)==1
exec(compile(text.split(mark,1)[0],str(E),'exec'),globals())
source=json.loads((S/'EXP2413/proof.json').read_bytes())
scope={(r['h'],r['edge']):r for r in source['rows'] if not r['sameRawAffinePlane']}
assert len(scope)==101
counts=defaultdict(Counter); rows=[]
for src in json.load(sys.stdin):
    H=src['h']; g=src['group']
    for e in src.get('rims',[]):
        p=scope.pop((H,e['edge']),None)
        if p is None:
            continue
        assert e['status']=='joined' and (src['config'],src['code'],src['expanded'],src['stream'],e['ellipse'])==(
            p['config'],p['code'],p['frame'],p['stream'],p['ellipse'])
        o=e['source']; M,N,X=(v(o,k)for k in ('centre','normal','x_axis'))
        Y=cross(N,X)
        a,=v(o,'major_radius');b,=v(o,'minor_radius')
        c=counts[g];c['edges']+=1
        q=dict(h=H,g=g,c=src['code'],cfg=src['config'],frame=src['expanded'],stream=src['stream'],
               edge=e['edge'],ellipse=e['ellipse'],rows=[])
        if not (dot(N,N)>0 and dot(Y,Y)>0 and 0<b<=a):
            c['basisRefused']+=1;q['state']='basis withheld';rows.append(q);continue
        Xg=tuple(x-u*dot(X,N)/dot(N,N) for x,u in zip(X,N,strict=True))
        Nr=cross(X,Y)
        assert dot(X,Y)==dot(Xg,Y)==dot(Xg,N)==0
        assert dot(Nr,Nr)>0 and dot(Xg,Xg)>0
        assert dot(X,N)!=0 and dot(cross(Nr,N),cross(Nr,N))>0
        xx,yy=dot(X,X),dot(Y,Y); gg=dot(Xg,Xg)
        for f,w in zip(e['uses'],p['endpoints'],strict=True):
            assert (f['fin'],f['vertex'])==(w['fin'],w['vertex'])
            B=[tuple(x-o for x in cell(t)) for t,o in zip(f['point'],M,strict=True)]
            point=tuple(Q(struct.unpack('>d',bytes.fromhex(t))[0])-o for t,o in zip(f['point'],M,strict=True))
            u=dict(fin=f['fin'],vertex=f['vertex'])
            c['endpoints']+=1
            for name,J,U,k,l in [('raw',Nr,X,a*a*xx*xx,b*b*yy*yy),
                                 ('geometric',N,Xg,a*a*gg,b*b*yy)]:
                sec=plane_vertices(B,J); alt=clip_section(B,J)
                assert set(sec)==set(alt)
                if name=='geometric':
                    assert (not sec)==w['ellipsePlane']['cellExcludes']
                if not sec:
                    u[name]=dict(status='saved cell outside plane')
                else:
                    lo,hi=range_on_section(sec,B,U,Y,k,l)
                    assert (lo,hi)==ordered_extrema(alt,B,U,Y,k,l)
                    assert all(in_box(z,B) and not dot(z,J) for z in sec)
                    u[name]=dict(status='ellipse equation excludes cell' if lo>1 or hi<1 else 'closed cell admits point',
                                 sectionVertexCount=len(sec),rangeSigns=[sign(lo-1),sign(hi-1)],
                                 rangeOffsetBins=[bin0(lo-1),bin0(hi-1)],
                                 literalExact=not dot(point,J) and dot(point,U)**2/k+dot(point,Y)**2/l==1)
                c[name+': '+u[name]['status']]+=1
            q['rows'].append(u)
        for name in ('raw','geometric'):
            status='endpoints compatible'
            if any(z[name]['status']=='saved cell outside plane' for z in q['rows']):
                status='at least one off-plane cell'
            elif any(z[name]['status']=='ellipse equation excludes cell' for z in q['rows']):
                status='at least one equation exclusion'
            q[name]=status
            c[name+' edge: '+status]+=1
        rows.append(q)
assert not scope
print(json.dumps(dict(counts=counts,rows=rows),sort_keys=True,separators=(',',':')))
