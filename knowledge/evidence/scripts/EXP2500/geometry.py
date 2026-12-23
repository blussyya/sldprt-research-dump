from pathlib import Path
import subprocess,json,hashlib,lzma,sys
from fractions import Fraction
from collections import Counter
w=Path(sys.argv[1]).resolve();s=w/'research/knowledge/evidence/scripts';base=(s/'EXP1730/read.cjs').read_text();p=base.index('function inspect(');q=base.index('let oleLib;',p)
geometry=(s/'EXP2356/inspect.inc').read_text()
box=[4,12,19,22,23,25,27,28,36,44,47,48,51,53,55,57,58,60,63,64,66,69,70,77,79,80,81,88,89,90,92,93,96,97,99,102,104,107,113]
head="""process.argv.splice(1,0,'archive.cjs');const fs0=require('node:fs'),cp0=require('node:child_process'),d0=fs0.readFileSync.bind(fs0),src0=new Set(process.argv.slice(5,7));fs0.readFileSync=(p,...a)=>src0.has(p)?cp0.execFileSync('xz',['-dc',p],{maxBuffer:64*1024*1024}):d0(p,...a);
"""
hook=geometry+f'''const memberPin=new Map(JSON.parse(require('node:child_process').execFileSync('xz',['-dc',S+'/EXP2464/proof.json.xz'],{{maxBuffer:64*1024*1024}})).frames.map(r=>[r.h+':'+r.i+':'+r.j,r]));
function inspect(xt,g,t,proof){{
 if(!((proof.h.startsWith('d2515121')&&{json.dumps(box)}.includes(proof.frame))||['346a04bc','766ad273'].some(h=>proof.h.startsWith(h))))return null;
 const m=memberPin.get(proof.h+':'+proof.stream+':'+proof.frame),b=g.nodes.filter(n=>n.name==='BODY');
 assert(m&&m.expandedDigest===proof.expandedDigest&&m.streamDigest===proof.streamDigest&&m.cfg===proof.config&&m.c===proof.code&&m.member===1&&b.length===1&&b[0].index===m.owner);
 assert(m.memberSpan[1]-m.memberSpan[0]===4&&xt.readInt32BE(m.memberSpan[0])===1&&m.header?.flag===0);
 return {{geometry:geometry(xt,g),membership:{{owner:m.owner,member:m.member,memberSpan:m.memberSpan,header:m.header}}}};
}}
'''
rr=subprocess.run(['node','-e',head+base[:p]+hook+base[q:],'--',str(w/'reader-7fc7a2e'),str(s),str(w/'research'),str(s/'EXP1670/scope.json.xz'),str(s/'EXP1688/proof.json.xz')],capture_output=True,timeout=180)
if rr.returncode: print(rr.stderr.decode()[-2000:]);raise SystemExit(rr.returncode)
a=(s/'EXP2356/check.py').read_text();D={};exec(compile(a[:a.index('S=Path(sys.argv[1])')],'check.py','exec'),D)
vec,sub,cross,dot,sq=[D[k] for k in ('vec','dis','cross','dot','sq')]
def sign(x):return (x>0)-(x<0)
def sgn(n):return {'+':1,'-':-1}[n['c']['sense']]
def group(G,t):return [n for n in G.values() if n['type']==t]
def proof_box(G,T):
 pts={n['id']:vec(G[n['p']['point']],'pvec')for n in group(G,'VERTEX')}
 lo=tuple(min(p[i] for p in pts.values()) for i in range(3));hi=tuple(max(p[i] for p in pts.values())for i in range(3))
 assert len(set(pts.values()))==8 and all(a<b for a,b in zip(lo,hi)) and all(all(p[i] in (lo[i],hi[i]) for i in range(3)) for p in pts.values())
 sides=set()
 for l in T['orderedLoops']:
  f=G[l['face']];s=G[l['surface']];n=vec(s,'normal');o=vec(s,'pvec');i,=[i for i in range(3)if n[i]]
  k=-1 if o[i]==lo[i] else 1 if o[i]==hi[i] else 0;assert k and sign(n[i])*sgn(f)*sgn(s)==k
  assert (i,k) not in sides;sides.add((i,k));P=[pts[a['startVertex']] for a in l['fins']]
  assert len(P)==4 and len(set(P))==4 and all(p[i]==o[i] for p in P)
  assert set(P)=={p for p in pts.values() if p[i]==o[i]}
  assert all(sum(x!=y for x,y in zip(p,q))==1 for p,q in zip(P,P[1:]+P[:1]))
  assert sign(dot(cross(sub(P[1],P[0]),sub(P[2],P[1])),n))*sgn(f)*sgn(s)==1
 assert len(sides)==6
 return {'family':'exact outward rectangular box'}
def proof_tube(G,T):
 faces=group(G,'FACE'); cy=[];pl=[]
 for f in faces:
  q=G[f['p']['surface']];n=vec(q,'axis' if q['type']=='CYLINDER' else 'normal');x=vec(q,'x_axis');o=vec(q,'pvec')
  assert sq(n)==sq(x)==1 and not dot(n,x)
  v=dict(id=f['id'],n=n,o=o,s=sgn(f)*sgn(q));
  if q['type']=='CYLINDER':v['r'],=vec(q,'radius');cy.append(v)
  else:pl.append(v)
 cy.sort(key=lambda x:x['r']);assert len(cy)==len(pl)==2
 inner,outer=cy;A=outer['n'];O=outer['o']
 assert 0<inner['r']<outer['r'] and inner['s']==-1 and outer['s']==1 and not any(cross(inner['n'],A)) and not any(cross(sub(inner['o'],O),A))
 for c in pl:
  assert not any(cross(c['n'],A));c['z']=dot(sub(c['o'],O),A);c['sense']=sign(dot(c['n'],A))*c['s']
 pl.sort(key=lambda x:x['z']);assert pl[0]['z']<pl[1]['z'] and [c['sense'] for c in pl]==[-1,1]
 walls={u['id']:u for u in cy};caps={u['id']:u for u in pl};groups={n['id']:set()for n in faces};edgeUses={}
 for l in T['orderedLoops']:
  f=l['face'];q,=l['fins'];c=G[q['curve']];r,=vec(c,'radius');n=vec(c,'normal');o=vec(c,'centre')
  assert not any(cross(n,A)) and not any(cross(sub(o,O),A))
  j,=[i for i,p in enumerate(pl)if p['z']==dot(sub(o,O),A)];wall,=[u for u in cy if u['r']==r]
  wind=sign(dot(n,A))*q['traversalParameterSign']
  if f in caps:assert pl[j]['id']==f and wind*pl[j]['sense']==(-1 if wall is inner else 1)
  else:assert wall['id']==f
  groups[f].add((j,wall['id']));edgeUses.setdefault(q['edge'],[]).append((f,j,wall['id'],wind))
 assert all(groups[p['id']]=={(j,w['id'])for w in cy}for j,p in enumerate(pl))
 assert all(groups[w['id']]=={(j,w['id'])for j in (0,1)}for w in cy)
 assert len(edgeUses)==4
 for a,b in edgeUses.values():
  assert a[1:3]==b[1:3] and a[3]==-b[3] and {a[0],b[0]}=={pl[a[1]]['id'],a[2]}
 return {'family':'exact whole coaxial tube'}
def stable(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def digest(x):return hashlib.sha256(stable(x)).hexdigest()
def exact_volume(G,family):
    def shape_vector(n,k):return vec(n,k)
    if family=='exact outward rectangular box':
        pts=[vec(G[n['p']['point']],'pvec') for n in group(G,'VERTEX')]
        a=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
        vol=a[0]*a[1]*a[2];assert vol>0
        return ['exact rational m^3',str(vol)]
    cy=[n for n in group(G,'CYLINDER')];pl=[n for n in group(G,'PLANE')]
    assert len(cy)==len(pl)==2
    R=sorted(vec(n,'radius')[0] for n in cy)
    A=vec(cy[0],'axis');assert sq(A)==1
    height=abs(dot(sub(vec(pl[1],'pvec'),vec(pl[0],'pvec')),A))
    vol=height*(R[1]**2-R[0]**2);assert vol>0
    return ['exact rational coefficient times pi m^3',str(vol)]
out=[];extended=[]
for f in json.loads(rr.stdout):
    m=f.pop('membership');G={n['id']:n for n in f.pop('geometry')};key=[f['h'][:8],f['frame'],f['expandedDigest'][:12]]
    t=D['run'](G);p=proof_box(G,t) if f['h'].startswith('d2515121') else proof_tube(G,t)
    f.update(p,topology=t['topology'],localToleranceStates=t['localToleranceStates']);out.append(f)
    strictFrames=[]
    for n in group(G,'PLANE')+group(G,'CYLINDER'):
        z=vec(n,'axis' if n['type']=='CYLINDER' else 'normal');x=vec(n,'x_axis')
        strictFrames.append(sq(z)==sq(x)==1 and not dot(z,x))
    lineUnits=[sq(vec(n,'direction'))==1 for n in group(G,'LINE')]
    extended.append({'h':f['h'],'stream':f['stream'],'frame':f['frame'],'expandedDigest':f['expandedDigest'],
                    'membership':m,'exactVolume':exact_volume(G,p['family']),
                    'unitPerpendicularSurfaceFrames':[sum(strictFrames),len(strictFrames)],
                    'unitLineDirections':[sum(lineUnits),len(lineUnits)],'shellRoutes':t['shellRoutes'],
                    'precisionRoster':t['precisionRoster'],'boundaryEvidenceDigest':digest({k:t[k] for k in ('shellRoutes','orderedLoops','finiteCarrierBounds')})})
assert len(out)==41 and Counter(f['family'] for f in out)=={'exact outward rectangular box':39,'exact whole coaxial tube':2}
assert digest(out)=='f6f6f5754158cdc14ed3fe66355ff4ec281487b3d3cf3e3592fc3cbf801e070b'
assert {f['frame'] for f in out if f['h'].startswith('d2515121')}==set(box)
assert {f['h'][:8] for f in out if f['family']=='exact whole coaxial tube'}=={'346a04bc','766ad273'}
print(json.dumps({'baselineDigest':digest(out),'rows':out,'supplement':extended},sort_keys=True,separators=(',',':')))
