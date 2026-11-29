// EXP-125 (NQ-078): head_face's contact edges on blend 15483 against the exact contact, found
// without 15483's spine.
// Blend 15483 is a 2 mm ball rolling between support 0, offset 15507 of B-surface 15506, and
// support 1, blend 15482 of radius 0: a crease, the intersection of offset 15921/15481 of B-surface
// 15923 (d = -2 mm) and B-surface 15500. Its spine is the intersection of offset 15478 of 15506 and
// the 2 mm pipe 15480 round that crease.
//  - an edge on support 1 lies on the crease: its error is its distance from the crease, solved here
//    in each point's normal plane from 15921 and 15500 directly;
//  - an edge on support 0: the exact contact Q = 15507(u, v) next to X is where the ball centre over
//    it, 15478(u, v) (same basis, same (u, v)), is 2 mm from the crease, with Q in X's normal plane.
// The feet are this script's own Newton (seeded from the point before) and are checked by their
// tangency residual; only the converter's evaluator is used (REF picks the copy, CONV the converter
// whose fit of the edge is measured). Also printed: the reference the EXP-121 disprove agent used
// (the nearest point of the fitted spine of 15483, then its contact), split along and across the edge.
// With ROWS=1 it also measures the fitted surface's boundary rows v = 0 and v = 1 against the exact
// contact on the support each row is on (NQ-078: blendSurface checks the pipe distance only, and
// along a contact the pipe and the support are tangent, so a row that slid sideways shows in neither).
// usage: node contact3.js <part> <face> <edge> [points]
const fs=require('fs'),CONV=process.env.CONV||'/home/user/solidworks-converters',REF=process.env.REF||CONV;
const S=require(CONV+'/src'),N=require(CONV+'/src/brep/native'),Fit=require(CONV+'/src/brep/fit'),G=require(REF+'/src/geom/eval');
const {add,sub,mul,dot,cross,norm,unit,dist}=G;
const [part,fid,eid,np]=[process.argv[2],+process.argv[3],+process.argv[4],+(process.argv[5]||200)];
const M=N.build(S.readBrep(fs.readFileSync(part)).parsed),face=M.faces.find(f=>f.id===fid),B=face.surface;
const sp15483=B.spine.basis||B.spine,O0=sp15483.surfaces[0],S0=B.surfaces[0],crease=B.surfaces[1];
const ck=crease.spine.basis||crease.spine,[SA,SB]=ck.surfaces,r=Math.abs(B.range[0]);
console.log('blend',B.node,'r',r,'| support 0',S0.type,S0.node,'d',S0.d,'| spine offset',O0.type,O0.node,'d',O0.d,'| crease: blend',crease.node,'range',crease.range,'=',SA.type,SA.node,'d',SA.d,'basis',SA.basis.node,'and',SB.type,SB.node);
if(S0.basis!==O0.basis)throw Error('support 0 and the spine offset have different bases');

function foot(s,p,u,v){
  const h=1e-6;let e;
  for(let it=0;it<100;it++){e=G.surfaceEval(s,u,v);const q=sub(e.p,p);
    const eu1=G.surfaceEval(s,u+h,v),eu0=G.surfaceEval(s,u-h,v),ev1=G.surfaceEval(s,u,v+h),ev0=G.surfaceEval(s,u,v-h);
    const suu=mul(sub(eu1.du,eu0.du),1/(2*h)),svv=mul(sub(ev1.dv,ev0.dv),1/(2*h)),suv=mul(add(sub(eu1.dv,eu0.dv),sub(ev1.du,ev0.du)),1/(4*h));
    const g1=dot(q,e.du),g2=dot(q,e.dv),a=dot(e.du,e.du)+dot(q,suu),b=dot(e.du,e.dv)+dot(q,suv),c=dot(e.dv,e.dv)+dot(q,svv),det=a*c-b*b;
    const du=-(c*g1-b*g2)/det,dv=-(a*g2-b*g1)/det;u+=du;v+=dv;if(Math.abs(du)+Math.abs(dv)<1e-15)break;}
  e=G.surfaceEval(s,u,v);const n=unit(cross(e.du,e.dv)),q=sub(p,e.p);
  return {u,v,q:e.p,n,d:dot(q,n),tan:norm(sub(q,mul(n,dot(q,n))))};
}
function seedFoot(s,p){const base=s.type==='offset'?s.basis:s,[[u0,u1],[v0,v1]]=G.surfaceRange(base);let best=null;
  for(let i=-8;i<=72;i++)for(let j=-8;j<=72;j++){const u=u0+(u1-u0)*i/64,v=v0+(v1-v0)*j/64,d=dist(G.surfaceEval(s,u,v).p,p);if(!best||d<best.d)best={u,v,d};}
  return foot(s,p,best.u,best.v);}
const seeds=new Map(),footOf=(s,p)=>{const z=seeds.get(s),f=z?foot(s,p,z.u,z.v):seedFoot(s,p);
  // a seeded foot that went somewhere else is redone from the grid
  const g=z&&f.tan>1e-12?seedFoot(s,p):f;seeds.set(s,{u:g.u,v:g.v});return g;};
let maxTan=0;
// the crease point in the plane through g normal to T: Newton on [d_A, d_B, (Y - g).T]
function creaseAt(g,T){let Y=g,a,b;
  for(let it=0;it<60;it++){a=footOf(SA,Y);b=footOf(SB,Y);maxTan=Math.max(maxTan,a.tan,b.tan);
    const F=[a.d,b.d,dot(sub(Y,g),T)],c0=cross(b.n,T),c1=cross(T,a.n),c2=cross(a.n,b.n),det=dot(a.n,c0);
    const D=mul(add(add(mul(c0,F[0]),mul(c1,F[1])),mul(c2,F[2])),-1/det);Y=add(Y,D);if(norm(D)<1e-17)break;}
  a=footOf(SA,Y);b=footOf(SB,Y);
  return {Y,miss:Math.max(Math.abs(a.d),Math.abs(b.d)),t:unit(cross(a.n,b.n)),angle:Math.acos(Math.min(1,Math.abs(dot(a.n,b.n))))*180/Math.PI};}
// nearest crease point to C, for support 0's ball centres: on the converter's own fit of the crease
// (spineOf at 1e-10), which is first checked here against the crease solved directly. (Solving the
// nearest point directly inside the contact's Newton took over 2 hours for one boundary row.)
const creaseFit=Fit.spineOf(crease,1e-10).curve;let ct;
{const [a,b]=G.curveRange(creaseFit);let w=0;for(let i=0;i<=100;i++){const t=a+(b-a)*i/100,X=G.curvePoint(creaseFit,t),x=creaseAt(X,unit(G.curveTangent(creaseFit,t)));w=Math.max(w,dist(X,x.Y));}
 console.log('the converter\'s crease fit against the crease solved directly, 101 points: up to',w.toExponential(2),'m');}
function creaseNearest(C){const r=G.curveProject(creaseFit,C,ct);ct=r.t;return {Y:G.curvePoint(creaseFit,r.t)};}

const e=M.edges.get(eid);let c=e.curve;if(c.type==='trimmed')c=c.basis;
const P=e.v.map(v=>M.vertices.get(v).p);
const offS0=Math.max(...P.map(p=>Math.abs(seedFoot(S0,p).d))),offCr=Math.max(...P.map(p=>dist(p,creaseAt(p,unit(cross(seedFoot(SA,p).n,seedFoot(SB,p).n))).Y)));
const k=offS0<=offCr?0:1;
console.log('edge',eid,'vertices from support 0',offS0.toExponential(2),'from the crease',offCr.toExponential(2),'-> support',k,'| edge tol',e.tolerance);

const t0=Date.now(),R=Fit.blendSurface(B,face,M,{tolerance:1e-8});
const fo={tolerance:1e-8,faceOf:new Map(M.faces.map(f=>[f.id,f])),vertexTolerance:e.v.map(v=>M.vertices.get(v).tolerance||0)};
const res=Fit.edgeCurve(e,{...c,surface:R.surface},P[0],P[1],fo);
console.log('converter',CONV,'| face fit',R.error.toExponential(3),'edge fit',res.error.toExponential(3),((Date.now()-t0)/1000).toFixed(1)+' s');

// support 0: (u, v) on 15506's normal line, Newton on [|15478(u,v) - crease| - r, (15507(u,v) - X).T]
let uv=null;
function exact0(X,T){if(!uv){const f=seedFoot(S0,X);uv={u:f.u,v:f.v};}let {u,v}=uv;
  const F=(u,v)=>{const C=G.surfaceEval(O0,u,v).p,y=creaseNearest(C);return [dist(C,y.Y)-r,dot(sub(G.surfaceEval(S0,u,v).p,X),T)];};
  let g=F(u,v);const h=1e-8;
  for(let it=0;it<40;it++){const gu=F(u+h,v),gv=F(u,v+h),a=(gu[0]-g[0])/h,b=(gv[0]-g[0])/h,cc=(gu[1]-g[1])/h,d=(gv[1]-g[1])/h,det=a*d-b*cc;
    const du=-(d*g[0]-b*g[1])/det,dv=-(a*g[1]-cc*g[0])/det;u+=du;v+=dv;g=F(u,v);if(Math.abs(du)+Math.abs(dv)<1e-15)break;}
  uv={u,v};return {Q:G.surfaceEval(S0,u,v).p,res:Math.max(Math.abs(g[0]),Math.abs(g[1]))};}
const exact1=(X,T)=>{const x=creaseAt(X,T);return {Q:x.Y,res:x.miss,angle:x.angle};};

const spf=Fit.spineOf(B,1e-8).curve,cache=new Map();
const ref2=X=>{const t=G.curveProject(spf,X).t;return Fit.contact(B,k,G.curvePoint(spf,t),cache);};
let W={d:0},W2={d:0},maxRes=0,minAngle=Infinity;
for(let i=0;i<=np;i++){const t=res.t0+(res.t1-res.t0)*i/np,X=G.curvePoint(res.curve,t),T=unit(G.curveTangent(res.curve,t));
  const x=k?exact1(X,T):exact0(X,T),d=dist(X,x.Q),Q2=ref2(X),w=sub(Q2,X),along=Math.abs(dot(w,T)),across=norm(sub(w,mul(T,dot(w,T))));
  maxRes=Math.max(maxRes,x.res);if(x.angle!==undefined)minAngle=Math.min(minAngle,x.angle);
  if(d>W.d)W={d,i};if(norm(w)>W2.d)W2={d:norm(w),along,across,i};
  if(i%(np/20)===0)console.log(`  ${(i/np).toFixed(2)} to the exact contact ${d.toExponential(2)} | to the fitted-spine reference ${norm(w).toExponential(2)} (along the edge ${along.toExponential(2)}, across ${across.toExponential(2)})${x.angle!==undefined?' | crease angle '+x.angle.toFixed(2)+' deg':''}`);}
console.log(`edge ${eid}: max distance to the exact contact ${W.d.toExponential(3)} m at ${(W.i/np).toFixed(3)}; to the fitted-spine reference ${W2.d.toExponential(3)} m at ${(W2.i/np).toFixed(3)} (along ${W2.along.toExponential(2)}, across ${W2.across.toExponential(2)})`);
console.log(`  solver residual up to ${maxRes.toExponential(2)} m, foot tangency residual up to ${maxTan.toExponential(2)} m${minAngle<Infinity?', smallest angle between the crease surfaces '+minAngle.toFixed(2)+' deg':''}`);
// each vertex's solve is seeded from the solution at the fitted edge's end next to it: started from
// a grid point instead, the solver at 11178's vertex 1 (the start of the spine) converged 3.8 mm away
for(const [j,p] of P.entries()){uv=null;const te=j?res.t1:res.t0,T=unit(G.curveTangent(res.curve,te)),E=G.curvePoint(res.curve,te),xe=k?exact1(E,T):exact0(E,T),x=k?exact1(p,T):exact0(p,T);
  console.log(`  control: vertex ${j} to the exact contact ${dist(p,x.Q).toExponential(2)} m (vertex tolerance ${fo.vertexTolerance[j]}); the edge's end ${dist(E,p).toExponential(2)} m from the vertex, ${dist(E,xe.Q).toExponential(2)} m from the exact contact`);}

if(process.env.ROWS){for(const v of [0,1]){
  const mid=G.surfaceEval(R.surface,0.5,v).p,dS0=Math.abs(seedFoot(S0,mid).d),dCr=dist(mid,creaseAt(mid,unit(cross(seedFoot(SA,mid).n,seedFoot(SB,mid).n))).Y),kk=dS0<=dCr?0:1;
  uv=null;seeds.clear();let W={d:0},Wp={d:0},n2=np;
  for(let i=0;i<=n2;i++){const u=i/n2,ev=G.surfaceEval(R.surface,u,v),X=ev.p,T=unit(ev.du),x=kk?exact1(X,T):exact0(X,T),d=dist(X,x.Q);
    // the pipe distance, which is what the fit measures
    const t=G.curveProject(spf,X).t,dp=Math.abs(dist(X,G.curvePoint(spf,t))-r);
    if(d>W.d)W={d,u};if(dp>Wp.d)Wp={d:dp,u};}
  console.log(`row v = ${v} (on support ${kk}): max distance to the exact contact ${W.d.toExponential(3)} m at u ${W.u.toFixed(4)}; max distance from the pipe round the fitted spine ${Wp.d.toExponential(3)} m at u ${Wp.u.toFixed(4)}`);}}
