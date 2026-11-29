// Generic version (blend face id as 5th argument, samples 4th). Fitted edges of a crease blend against exact references:
//   on offset15507 (face 13157): contact 0 of the exact spine (11196)
//   on the crease (face 12743, offset15921): the exact crease curve itself (11197, 11180)
// fitted -> exact (true nearest point on the exact curve), exact -> fitted (exact points between
// the stations of the fitted ends), ends against vertices, and the vertex against the curve.
//   node measure-edge-B.js <fit.json> <edgeId> [samples]
const g=require('./geo'),X=require('./exact'),L=require('./load')();
const fidB=+process.argv[5];const B=require('./spineBgen')(L,fidB);
const J=JSON.parse(require('fs').readFileSync(process.argv[2]));
const eid=+process.argv[3],M=+(process.argv[4]||1000);
const e=L.N.edges.get(eid),fe=J.edges[eid];
const faces=L.N.faces.filter(f=>f.loops.some(l=>l.coedges.some(c=>c.edge===eid))).map(f=>f.id);
const otherF=L.N.faces.find(f=>faces.includes(f.id)&&f.id!==fidB),os=otherF.surface,eqs=(a,b)=>a===b||(a.type===b.type&&a.type==='offset'&&a.d===b.d&&B.same(a.basis,b.basis))||B.same(a,b);const onCrease=B.creaseSurfs.some(q=>eqs(q,os));if(!onCrease&&!eqs(B.sup,os))throw Error('edge is on neither reference');
const Cv=onCrease?B.K:B.C,poly=onCrease?B.kpoly:B.spoly,pointOf=onCrease?(q=>q.c):B.contactO,tangentOf=onCrease?(q=>B.K.tangent(q)):null;
const seeds=poly.map(q=>{const s0=Cv.solve(q.c,[1,0,0],q.x);return Cv.solve(q.c,Cv.tangent(s0),q.x);});
const seedState=P=>seeds.reduce((a,q)=>g.dist(pointOf(q),P)<g.dist(pointOf(a),P)?q:a,seeds[0]);
const near=P=>X.nearest(Cv,P,seedState(P),pointOf,tangentOf);
const c=fe.curve,[a,z]=[fe.t0,fe.t1];
console.log(process.argv[2].split('/').pop(),'edge',eid,'faces',faces.join(','),onCrease?'reference: exact crease':'reference: exact contact on offset'+B.sup.node,'| converter reported',fe.error,'fromFin',fe.fromFin);
let worst={d:-1},over=0,prof=[];
for(let i=0;i<=M;i++){const t=a+(z-a)*i/M,P=g.curveDers(c,t).p,n=near(P);if(n.d>1e-8)over++;if(n.d>worst.d)worst={d:n.d,i};if(i%(M/10)===0)prof.push(`${i}:${n.d.toExponential(2)}`);}
console.log(' fitted -> exact: max',worst.d.toExponential(3),'at sample',worst.i,'of',M,'| over 1e-8:',over,'| profile',prof.join(' '));
const ends=[a,z].map(t=>near(g.curveDers(c,t).p));
for(const [k,v] of e.v.entries()){const V=L.N.vertices.get(v),n=near(V.p),end=g.curveDers(c,k?z:a).p;
  console.log(' vertex',v,'tol',V.tolerance.toExponential(2),': vertex -> exact',n.d.toExponential(3),'| fitted end -> vertex',g.dist(end,V.p).toExponential(3),'| fitted end -> exact',ends[k].d.toExponential(3),'| end vs vertex foot along the curve',g.dist(pointOf(n.state),pointOf(ends[k].state)).toExponential(3));}
// exact -> fitted between the ends' stations (planes along the chord)
const P0=ends[0].state.c,P1=ends[1].state.c,D=g.unit(g.sub(P1,P0)),L0=g.dot(g.sub(P1,P0),D);
let w2={d:-1},s=ends[0].state,n2=0;
for(let i=1;i<M;i++){const st=Cv.solve(g.add(P0,g.mul(D,L0*i/M)),D,s.x);if(!(st.res<1e-14))continue;s=st;n2++;const E=pointOf(st),f=g.curveFoot(c,E,Math.min(a,z),Math.max(a,z));if(!f.end&&f.d>w2.d)w2={d:f.d,i};}
console.log(' exact -> fitted:',n2,'points, max',w2.d.toExponential(3),'at',w2.i);
