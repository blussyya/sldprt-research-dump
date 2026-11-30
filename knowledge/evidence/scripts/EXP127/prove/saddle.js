// Near a T limit: on the offset O0 of support 0, h = (distance to support 1) - r. The spine is
// h = 0. Find the critical point of h (normals parallel) near the T point, h there, and its
// Hessian: h = 0 at the critical point means the two branches cross there (an X); h != 0 means
// they miss each other (a hyperbola) by about sqrt(2|h|/|lambda|).
const E=require('./exact'),L=require('./lib');
const FACE=+(process.argv[2]||2664);
const X=E.setup(FACE),sp=X.spine,Tp=sp.start.type==='T'?sp.start.p:sp.end.p;
const [S0,S1]=X.S,r=X.r,sig=X.sig;
const f0=L.foot(S0,Tp),f1=L.foot(S1,Tp);
let seed1=[f1.u,f1.v];
const O0=(u,v)=>{const e=L.normal(S0,u,v);return L.add(e.p,L.mul(e.n,sig[0]*r));};
const h=(u,v)=>{const q=O0(u,v),f=L.foot(S1,q,seed1);return sig[1]*f.d-r;};
// metric: tangent of O0 in metres per parameter
const e0=L.normal(S0,f0.u,f0.v),mu=L.norm(e0.su),mv=L.norm(e0.sv);
console.log('T point foot on S0 u,v',f0.u,f0.v,'|Su|',mu,'|Sv|',mv,'angle(Su,Sv)',Math.acos(L.dot(e0.su,e0.sv)/mu/mv));
console.log('h at T foot',h(f0.u,f0.v));
// gradient-zero Newton in metric coordinates (x = (u-u0) mu, y = (v-v0) mv)
let u=f0.u,v=f0.v;const du=1e-6/mu,dv=1e-6/mv; // 1 um steps for differences
const grad=(u,v,k)=>{const a=k||1;return [(h(u+du*a,v)-h(u-du*a,v))/(2*du*a),(h(u,v+dv*a)-h(u,v-dv*a))/(2*dv*a)];};
const hess=(u,v)=>{const H00=(h(u+du,v)-2*h(u,v)+h(u-du,v))/(du*du),H11=(h(u,v+dv)-2*h(u,v)+h(u,v-dv))/(dv*dv),
  H01=(h(u+du,v+dv)-h(u+du,v-dv)-h(u-du,v+dv)+h(u-du,v-dv))/(4*du*dv);return [[H00,H01],[H01,H11]];};
for(let it=0;it<20;it++){const g=grad(u,v),H=hess(u,v),d=L.solve(H,g.map(x=>-x));u+=d[0];v+=d[1];
  if(Math.abs(d[0])*mu<1e-13&&Math.abs(d[1])*mv<1e-13)break;}
const H=hess(u,v),g=grad(u,v);
// Hessian in metres: divide by the metric
const Hm=[[H[0][0]/(mu*mu),H[0][1]/(mu*mv)],[H[0][1]/(mu*mv),H[1][1]/(mv*mv)]];
const tr=Hm[0][0]+Hm[1][1],det=Hm[0][0]*Hm[1][1]-Hm[0][1]*Hm[0][1],l1=tr/2+Math.sqrt(tr*tr/4-det),l2=tr/2-Math.sqrt(tr*tr/4-det);
const P=O0(u,v),hs=h(u,v);
console.log('critical point (u,v)',u,v,'grad (per m)',g[0]/mu,g[1]/mv);
console.log('critical point distance from Parasolid T point',L.dist(P,Tp),'m');
console.log('h at critical point',hs,'m; Hessian eigenvalues',l1,l2,'1/m');
const ang=Math.atan(Math.sqrt(Math.abs(l1/l2)));
console.log('asymptote half-angle',ang,'rad; branch miss distance sqrt(2|h|/|l|):',Math.sqrt(2*Math.abs(hs)/Math.abs(l1)),Math.sqrt(2*Math.abs(hs)/Math.abs(l2)),'m');
// how h changes if the critical value is perturbed by 1e-12 m: miss distance sensitivity
console.log('miss distance for |h| = 1e-12, 1e-11, 1e-10:',[1e-12,1e-11,1e-10].map(x=>Math.sqrt(2*x/Math.max(Math.abs(l1),Math.abs(l2))).toExponential(2)).join(', '));
