// A fitted contact edge (fit-run.js JSON) against the exact contact curve of its blend (blend on two
// B-surface supports): fitted -> exact (true nearest point on the exact contact curve, dense) and
// exact -> fitted (exact contact points between the vertices' stations, to the fitted curve).
// Also each end against its vertex, and the vertex against the exact curve (its own tolerance).
//   node measure-edge-A.js <fit.json> <edgeId> <blendFaceId> [samples]
const g=require('./geo'),X=require('./exact'),S=require('./spines'),L=require('./load')();
const J=JSON.parse(require('fs').readFileSync(process.argv[2]));
const eid=+process.argv[3],fid=+process.argv[4],M=+(process.argv[5]||2000);
const e=L.N.edges.get(eid),fe=J.edges[eid],b=L.face(fid).surface,sp=b.spine;
const C=S.twoOffsetsOf(sp,'ab'),poly=S.polyline(C,sp.chart[0],sp.end.p,1e-5),Tp=sp.start.p;
// which support the edge lies on: the face other than the blend face
const other=L.N.faces.find(f=>f.id!==fid&&f.loops.some(l=>l.coedges.some(c=>c.edge===eid)));
const sup=other.surface;const side=sup===C.A.b||(sup.type==='bspline'&&JSON.stringify(sup.ctrl)===JSON.stringify(C.A.b.ctrl))?'A':'B';
const cpt=q=>side==='A'?q.baseA:q.baseB;
const seedState=P=>{let bi=0,bd=Infinity;poly.forEach((q,k)=>{const d=g.dist(cpt(q),P);if(d<bd){bd=d;bi=k;}});return poly[bi];};
const nearC=P=>X.nearest(C,P,seedState(P),cpt,null);
const c=fe.curve,[a,z]=[fe.t0,fe.t1];
console.log('edge',eid,'on support',sup.node,'(offset side',side+') converter reported',fe.error,'fromFin',fe.fromFin);
let worst={d:-1},over=0;const prof=[];
for(let i=0;i<=M;i++){const t=a+(z-a)*i/M,P=g.curveDers(c,t).p,n=nearC(P);if(n.d>1e-8)over++;if(n.d>worst.d)worst={d:n.d,i,dT:g.dist(n.state.c,Tp)};if(i%(M/20)===0)prof.push(`i=${i} dT=${g.dist(n.state.c,Tp).toExponential(3)} d=${n.d.toExponential(2)}`);}
console.log(' fitted -> exact: max',worst.d.toExponential(3),'at sample',worst.i,'of',M,'(dT',worst.dT.toExponential(4)+') | over 1e-8:',over);
console.log('   '+prof.join('\n   '));
// vertices
for(const [k,v] of e.v.entries()){const V=L.N.vertices.get(v),n=nearC(V.p),end=g.curveDers(c,k?z:a).p;
  console.log(' vertex',v,'tol',V.tolerance,': vertex -> exact contact',n.d.toExponential(3),'| fitted end -> vertex',g.dist(end,V.p).toExponential(3),'| fitted end -> exact',nearC(end).d.toExponential(3),'| dT',g.dist(n.state.c,Tp).toExponential(4));}
// exact -> fitted: exact contact points between the stations of the two fitted ends
const ends=[a,z].map(t=>nearC(g.curveDers(c,t).p));
const P0=ends[0].state.c,P1=ends[1].state.c,D=g.unit(g.sub(P1,P0));
let w2={d:-1};let s=ends[0].state;const L0=g.dot(g.sub(P1,P0),D);
for(let i=1;i<M;i++){const G=g.add(P0,g.mul(D,L0*i/M));const st=C.solve(G,D,s.x);if(!(st.res<1e-14))continue;s=st;const E=cpt(st),f=g.curveFoot(c,E,Math.min(a,z),Math.max(a,z));if(!f.end&&f.d>w2.d)w2={d:f.d,i};}
console.log(' exact -> fitted (stations along the chord between the ends): max',w2.d.toExponential(3),'at',w2.i,'of',M);
