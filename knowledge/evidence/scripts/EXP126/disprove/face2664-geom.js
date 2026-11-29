// Where face 2664's vertices sit along the exact spine, and the exact spine near its T end.
const g=require('./geo'),X=require('./exact'),S=require('./spines'),L=require('./load')();
const J=JSON.parse(require('fs').readFileSync('/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/disprove126/fit-ddbfd8f.json'));
for(const fid of [2664]){
const b=L.face(fid).surface,sp=b.spine,C=S.twoOffsetsOf(sp,'ab');
const fwd=S.polyline(C,sp.chart[0],sp.end.p,2e-5);
// march back from chart0 towards T with small steps
const T0=sp.start.p;let back=[];
try{back=S.polyline(C,sp.chart[0],T0,1e-6);}catch(e){console.log('back march stopped:',e.message);}
console.log('back march points',back.length,'last point to T',back.length?g.dist(back[back.length-1].c,T0).toExponential(2):'-');
let closest=Infinity,ci=-1;back.forEach((q,i)=>{const d=g.dist(q.c,T0);if(d<closest){closest=d;ci=i;}});
console.log('closest marched point to T',closest.toExponential(2),'at',ci,'normals angle there (rad)',back.length?Math.acos(Math.min(1,Math.abs(g.dot(back[ci].na,back[ci].nb)))).toExponential(2):'');
for(const k of [0,10,20,30,40,50,53,54,55]){if(back[k])console.log('  back',k,'dist to T',g.dist(back[k].c,T0).toExponential(3),'normal angle',Math.acos(Math.min(1,Math.abs(g.dot(back[k].na,back[k].nb)))).toExponential(3),'res',back[k].res.toExponential(1));}
const all=[...back.slice().reverse(),...fwd];
const len=[0];for(let i=1;i<all.length;i++)len.push(len[i-1]+g.dist(all[i].c,all[i-1].c));
const station=P=>{let bi=0,bd=Infinity;all.forEach((q,k)=>{const d=g.dist(q.c,P);if(d<bd){bd=d;bi=k;}});const n=X.nearest(C,P,all[bi]);return {s:len[bi],d:n.d,bi};};
console.log('spine length T..L',len[len.length-1].toExponential(4));
const f=L.face(fid);
for(const l of f.loops)for(const co of l.coedges){const e=L.N.edges.get(co.edge);for(const v of e.v){const V=L.N.vertices.get(v),st=station(V.p);console.log('edge',e.id,'vertex',v,'arc length from T',st.s.toExponential(4),'distance to spine',st.d.toExponential(6),'(r=0.002)');}}
// fitted surface u-range in arc length: the fitted spine at uRange ends
const c=J.faces[fid].spine,[t0,t1]=J.faces[fid].uRange;
for(const t of [t0,t1]){const P=g.curveDers(c,t).p,st=station(P);console.log('fit uRange end t',t,'arc length from T',st.s.toExponential(4),'off spine',st.d.toExponential(2));}
}
