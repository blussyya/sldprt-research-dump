// Part B edge 6075: the four extensions again, with exact derivatives (nurbsders.js) instead of differences.
const R='/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),fs=require('fs'),{surfDers}=require('./nurbsders.js');
const file='/home/user/sldprt-research-dump/test files online/2015/0739c559_[HEAD-COVR-MIL1-COMN-00] Facemask & Mouthguard (Master).SLDPRT';
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
const e=M.edges.get(6075),c=e.curve,b=c.basis,off=b.surface,q=off.basis,V=e.v.map(id=>M.vertices.get(id)),P1=V[1].p;
const f=x=>x.toExponential(3),{add,sub,mul,cross,unit,dist}=G;
const v0=q.kv[q.dv],v1=q.kv[q.ctrl[0].length],lo=Math.min(c.t0,c.t1),hi=Math.max(c.t0,c.t1),dOff=q.sense===-1?-off.d:off.d;
// control 1: own exact derivatives vs the converter's inside the range
{let m=0;for(const [u,v] of [[0,v0+1e-4],[0.3,(v0+v1)/2],[1,v1-1e-5]]){const D=surfDers(q,u,v,1,1),E=G.surfaceEval(q,u,v);m=Math.max(m,dist(D[0][0],E.p),dist(D[1][0],E.du)/1e3,dist(D[0][1],E.dv)/1e3);}console.log('[control] own exact derivatives vs converter in range (point m, derivatives /1e3):',f(m));}
// each extension gives point X(u,v) and partials Xu, Xv past v0 (b=v-v0<0), all from derivatives at (u, v0) or the polynomial
const ext={
  'tangent, no twist (converter as stored, u=-2.7e-17)':(u,v)=>{const D=surfDers(q,0,v0,1,1),bb=v-v0;return {p:add(add(D[0][0],mul(D[0][1],bb)),mul(D[1][0],u)),pu:D[1][0],pv:D[0][1]};},
  'tangent with twist (converter, u in range)':(u,v)=>{const D=surfDers(q,u,v0,1,1),bb=v-v0;return {p:add(D[0][0],mul(D[0][1],bb)),pu:add(D[1][0],mul(D[1][1],bb)),pv:D[0][1]};},
  'polynomial continuation of the first v span':(u,v)=>{const D=surfDers(q,u,v,1,1);return {p:D[0][0],pu:D[1][0],pv:D[0][1]};},
  '2nd-order Taylor at v0':(u,v)=>{const D=surfDers(q,u,v0,1,2),bb=v-v0;return {p:add(add(D[0][0],mul(D[0][1],bb)),mul(D[0][2],bb*bb/2)),pu:add(add(D[1][0],mul(D[1][1],bb)),mul(D[1][2],bb*bb/2)),pv:add(D[0][1],mul(D[0][2],bb))};},
};
const O=(F,u,v,d)=>{const x=F(u,v);return add(x.p,mul(unit(cross(x.pu,x.pv)),d===undefined?dOff:d));};
const ve=G.bsplineCurve(b.c2,lo).p[1];
// control 2: the two tangent variants against the converter's own offset evaluation
console.log('[control] own "no twist" vs converter at stored u:',f(dist(O(ext['tangent, no twist (converter as stored, u=-2.7e-17)'],0,ve),G.surfaceEval(off,-2.6973834947692418e-17,ve).p)),
  ' own "twist" vs converter at u=0:',f(dist(O(ext['tangent with twist (converter, u in range)'],0,ve),G.surfaceEval(off,0,ve).p)));
const cf=e.pcurves.find(pc=>pc.face===6272).curve,cylEnd=G.curvePoint(cf.basis,cf.t0);
const nearFin=X=>{let bt=0,bd=Infinity;for(let i=0;i<=2000;i++){const t=i/2000,d=dist(G.curvePoint(cf.basis,t),X);if(d<bd){bd=d;bt=t;}}
  let a=Math.max(0,bt-1/2000),z=Math.min(1,bt+1/2000);for(let k=0;k<100;k++){const m1=a+(z-a)*0.382,m2=a+(z-a)*0.618;if(dist(G.curvePoint(cf.basis,m1),X)<dist(G.curvePoint(cf.basis,m2),X))z=m2;else a=m1;}
  return dist(G.curvePoint(cf.basis,(a+z)/2),X);};
let inMax=0;for(let i=0;i<=40;i++){const t=lo+(hi-lo)*i/40,v=G.bsplineCurve(b.c2,t).p[1];if(v>=v0)inMax=Math.max(inMax,nearFin(O(ext['polynomial continuation of the first v span'],0,v)));}
console.log('inside the v range (all four agree there): offset fin to cylinder fin, max over the in-range points of 41:',f(inMax));
console.log('cylinder fin end to v6150:',f(dist(cylEnd,P1)),' v6150 tolerance',V[1].tolerance.toExponential(3),' edge tolerance',e.tolerance);
console.log('\nextension | end to v6150 | end to cylinder fin end | past-v0 stretch to cylinder fin (max of 21) | closest approach to v6150');
for(const [name,F] of Object.entries(ext)){const X=O(F,0,ve);let mx=0,ca=Infinity;
  for(let i=0;i<=20;i++){const v=ve+(v0-ve)*i/20;mx=Math.max(mx,nearFin(O(F,0,v)));}
  for(let i=0;i<=2000;i++){const v=ve+(v1-ve)*0.3*i/2000;ca=Math.min(ca,dist(O(F,0,v),P1));}
  console.log(`  ${name} | ${f(dist(X,P1))} | ${f(dist(X,cylEnd))} | ${f(mx)} | ${f(ca)}`);}
console.log('\nend-point spread as the offset distance changes (u radius at v0 4.99e-3 m):');
const A=ext['tangent, no twist (converter as stored, u=-2.7e-17)'],B=ext['tangent with twist (converter, u in range)'],C=ext['polynomial continuation of the first v span'];
for(const d of [0,0.001,0.002,0.003,0.004,0.0045,0.0048,dOff,0.0049,0.005,0.006,0.008])console.log(`  d=${d.toFixed(4)}  no-twist vs twist ${f(dist(O(A,0,ve,d),O(B,0,ve,d)))}  polynomial vs twist ${f(dist(O(C,0,ve,d),O(B,0,ve,d)))}`);
