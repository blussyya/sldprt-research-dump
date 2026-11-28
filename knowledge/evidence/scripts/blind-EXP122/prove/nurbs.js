// Independent NURBS evaluator (Cox-de Boor recursion, no code from the converter), for checking.
'use strict';
function findSpan(U,p,n,t){ // n = number of control points
  if(t>=U[n])return n-1; if(t<=U[p])return p;
  let lo=p,hi=n;while(hi-lo>1){const m=(lo+hi)>>1;if(t<U[m])hi=m;else lo=m;}return lo;}
function N(U,i,p,t){ // basis function value by recursion; used only within its span
  if(p===0)return (U[i]<=t&&t<U[i+1])?1:0;
  let a=0,b=0;const d1=U[i+p]-U[i],d2=U[i+p+1]-U[i+1];
  if(d1>0)a=(t-U[i])/d1*N(U,i,p-1,t);
  if(d2>0)b=(U[i+p+1]-t)/d2*N(U,i+1,p-1,t);
  return a+b;}
// all basis functions at t, nudging t off the right end into the last nonempty span
function basisAll(U,p,n,t){
  const lo=U[p],hi=U[n];let tt=Math.min(hi,Math.max(lo,t));
  const k=findSpan(U,p,n,tt);
  // at t==hi the half-open recursion returns 0: evaluate by symmetry via de Boor instead
  const out=new Array(n).fill(0);
  if(tt===hi){ // use limit from the left: evaluate at the span's own formula with t=hi using de Boor triangle
    // triangle (NURBS Book A2.2) works at the closed right end
    const Nn=[1],left=[0],right=[0];
    for(let j=1;j<=p;j++){left[j]=tt-U[k+1-j];right[j]=U[k+j]-tt;let saved=0;
      for(let r=0;r<j;r++){const temp=Nn[r]/(right[r+1]+left[j-r]);Nn[r]=saved+right[r+1]*temp;saved=left[j-r]*temp;}Nn[j]=saved;}
    for(let j=0;j<=p;j++)out[k-p+j]=Nn[j];return out;}
  for(let i=Math.max(0,k-p);i<=k;i++)out[i]=N(U,i,p,tt);
  return out;}
function curve(c,t){ // c: {degree, knots, ctrl[[x,y,z]], weights|null}
  const n=c.ctrl.length,B=basisAll(c.knots,c.degree,n,t);let x=0,y=0,z=0,W=0;
  for(let i=0;i<n;i++){if(!B[i])continue;const w=(c.weights?c.weights[i]:1)*B[i];x+=c.ctrl[i][0]*w;y+=c.ctrl[i][1]*w;z+=c.ctrl[i][2]*w;W+=w;}
  return [x/W,y/W,z/W];}
function surface(s,u,v){ // s: {du,dv,ku,kv,ctrl[u][v],weights[u][v]|null}; no extension: clamps to range
  const nu=s.ctrl.length,nv=s.ctrl[0].length,Bu=basisAll(s.ku,s.du,nu,u),Bv=basisAll(s.kv,s.dv,nv,v);
  let x=0,y=0,z=0,W=0;
  for(let i=0;i<nu;i++){if(!Bu[i])continue;for(let j=0;j<nv;j++){if(!Bv[j])continue;const w=(s.weights?s.weights[i][j]:1)*Bu[i]*Bv[j],q=s.ctrl[i][j];x+=q[0]*w;y+=q[1]*w;z+=q[2]*w;W+=w;}}
  return [x/W,y/W,z/W];}
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2]);
// distance from q to segment ab
function segDist(q,a,b){const ab=sub(b,a),aq=sub(q,a),L=ab[0]*ab[0]+ab[1]*ab[1]+ab[2]*ab[2];let s=L?(aq[0]*ab[0]+aq[1]*ab[1]+aq[2]*ab[2])/L:0;s=Math.max(0,Math.min(1,s));
  return {d:dist(q,[a[0]+ab[0]*s,a[1]+ab[1]*s,a[2]+ab[2]*s]),s};}
// Polyline of f over [a,b] (n segments) with a voxel hash for global nearest queries, then golden refinement on f.
function polyIndex(f,a,b,n,h){
  const T=[],P=[];for(let i=0;i<=n;i++){const t=a+(b-a)*i/n;T.push(t);P.push(f(t));}
  const key=(i,j,k)=>i+','+j+','+k,grid=new Map();
  for(let i=0;i<n;i++){const A=P[i],B=P[i+1];
    const lo=[0,1,2].map(d=>Math.floor(Math.min(A[d],B[d])/h)),hi=[0,1,2].map(d=>Math.floor(Math.max(A[d],B[d])/h));
    for(let x=lo[0];x<=hi[0];x++)for(let y=lo[1];y<=hi[1];y++)for(let z=lo[2];z<=hi[2];z++){const k=key(x,y,z);if(!grid.has(k))grid.set(k,[]);grid.get(k).push(i);}}
  function nearest(q){
    const c=q.map(x=>Math.floor(x/h));let best={d:Infinity,i:-1};
    for(let r=1;r<64;r++){
      for(let x=c[0]-r;x<=c[0]+r;x++)for(let y=c[1]-r;y<=c[1]+r;y++)for(let z=c[2]-r;z<=c[2]+r;z++){
        if(Math.max(Math.abs(x-c[0]),Math.abs(y-c[1]),Math.abs(z-c[2]))<r-1&&r>1)continue;
        const l=grid.get(key(x,y,z));if(!l)continue;for(const i of l){const s=segDist(q,P[i],P[i+1]);if(s.d<best.d)best={d:s.d,i,s:s.s};}}
      if(best.d<=(r-1)*h)break;   // anything outside the cube of radius r is at least (r-1)h away... conservative
    }
    // refine on f: golden section over the neighbouring segments
    let lo=T[Math.max(0,best.i-1)],hi=T[Math.min(n,best.i+2)];const g=(Math.sqrt(5)-1)/2;
    let x1=hi-g*(hi-lo),x2=lo+g*(hi-lo),f1=dist(q,f(x1)),f2=dist(q,f(x2));
    for(let k=0;k<200&&hi-lo>1e-17*(1+Math.abs(hi));k++){if(f1<f2){hi=x2;x2=x1;f2=f1;x1=hi-g*(hi-lo);f1=dist(q,f(x1));}else{lo=x1;x1=x2;f1=f2;x2=lo+g*(hi-lo);f2=dist(q,f(x2));}}
    const t=(lo+hi)/2,d=dist(q,f(t));
    return {d:Math.min(d,best.d),t};
  }
  return {nearest,T,P};
}
// two-sided distance between point functions f on [a,b] and g on [c,d]: max over n samples each way
function hausdorff(f,a,b,g,c,d,opts){
  opts=opts||{};const n=opts.n||4000,poly=opts.poly||100000,h=opts.h||5e-5;
  const If=polyIndex(f,a,b,poly,h),Ig=polyIndex(g,c,d,poly,h);
  let fg={d:0},gf={d:0};
  for(let i=0;i<=n;i++){const t=a+(b-a)*i/n,r=Ig.nearest(f(t));if(r.d>fg.d)fg={d:r.d,t};}
  for(let i=0;i<=n;i++){const t=c+(d-c)*i/n,r=If.nearest(g(t));if(r.d>gf.d)gf={d:r.d,t};}
  return {fToG:fg,gToF:gf,max:Math.max(fg.d,gf.d)};
}
module.exports={curve,surface,dist,hausdorff,polyIndex};
