// Own NURBS evaluator (The NURBS Book A2.1, A2.3, A3.6, A4.4), written for this check so the
// reference does not share code with the converter's src/geom/eval.js.
// Surface: {du,dv,ctrl[i][j]=[x,y,z],weights[i][j]|null,ku,kv}. Curve: {degree,ctrl,weights,knots}.
'use strict';
const add=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]],sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const mul=(a,k)=>[a[0]*k,a[1]*k,a[2]*k],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm=a=>Math.sqrt(a[0]*a[0]+a[1]*a[1]+a[2]*a[2]),unit=a=>mul(a,1/norm(a)),dist=(a,b)=>norm(sub(a,b));

function findSpan(n,p,u,U){ // n = number of control points - 1
  if(u>=U[n+1])return n;
  if(u<=U[p])return p;
  let lo=p,hi=n+1,mid=(lo+hi)>>1;
  while(u<U[mid]||u>=U[mid+1]){if(u<U[mid])hi=mid;else lo=mid;mid=(lo+hi)>>1;}
  return mid;
}
// ders[k][j]: k-th derivative of N_{i-p+j,p} at u
function dersBasis(i,u,p,nd,U){
  const ndu=[...Array(p+1)].map(()=>new Array(p+1).fill(0)),left=new Array(p+1),right=new Array(p+1);
  ndu[0][0]=1;
  for(let j=1;j<=p;j++){left[j]=u-U[i+1-j];right[j]=U[i+j]-u;let saved=0;
    for(let r=0;r<j;r++){ndu[j][r]=right[r+1]+left[j-r];const temp=ndu[r][j-1]/ndu[j][r];
      ndu[r][j]=saved+right[r+1]*temp;saved=left[j-r]*temp;}
    ndu[j][j]=saved;}
  const ders=[...Array(nd+1)].map(()=>new Array(p+1).fill(0));
  for(let j=0;j<=p;j++)ders[0][j]=ndu[j][p];
  const a=[new Array(p+1).fill(0),new Array(p+1).fill(0)];
  for(let r=0;r<=p;r++){let s1=0,s2=1;a[0][0]=1;
    for(let k=1;k<=nd;k++){let d=0;const rk=r-k,pk=p-k;
      if(r>=k){a[s2][0]=a[s1][0]/ndu[pk+1][rk];d=a[s2][0]*ndu[rk][pk];}
      const j1=rk>=-1?1:-rk,j2=(r-1<=pk)?k-1:p-r;
      for(let j=j1;j<=j2;j++){a[s2][j]=(a[s1][j]-a[s1][j-1])/ndu[pk+1][rk+j];d+=a[s2][j]*ndu[rk+j][pk];}
      if(r<=pk){a[s2][k]=-a[s1][k-1]/ndu[pk+1][r];d+=a[s2][k]*ndu[r][pk];}
      ders[k][r]=d;const t=s1;s1=s2;s2=t;}}
  let r=p;for(let k=1;k<=nd;k++){for(let j=0;j<=p;j++)ders[k][j]*=r;r*=(p-k);}
  return ders;
}
// Surface point and first derivatives (rational). Parameters are clamped to the knot range; the
// caller is told by `out` whether they were.
function surf(s,u,v){
  const nu=s.ctrl.length-1,nv=s.ctrl[0].length-1,U=s.ku,V=s.kv,p=s.du,q=s.dv;
  const u0=U[p],u1=U[nu+1],v0=V[q],v1=V[nv+1];
  const out=u<u0-1e-12*(u1-u0)||u>u1+1e-12*(u1-u0)||v<v0-1e-12*(v1-v0)||v>v1+1e-12*(v1-v0);
  const uc=Math.min(u1,Math.max(u0,u)),vc=Math.min(v1,Math.max(v0,v));
  const su=findSpan(nu,p,uc,U),sv=findSpan(nv,q,vc,V),Nu=dersBasis(su,uc,p,1,U),Nv=dersBasis(sv,vc,q,1,V);
  // homogeneous sums: A (point*w), w, and their u, v derivatives
  let A=[0,0,0],Au=[0,0,0],Av=[0,0,0],Auv=[0,0,0],w=0,wu=0,wv=0,wuv=0;
  for(let k=0;k<=p;k++){const i=su-p+k;
    for(let l=0;l<=q;l++){const j=sv-q+l,P=s.ctrl[i][j],W=s.weights?s.weights[i][j]:1;
      const b=Nu[0][k]*Nv[0][l],bu=Nu[1][k]*Nv[0][l],bv=Nu[0][k]*Nv[1][l],buv=Nu[1][k]*Nv[1][l];
      A=add(A,mul(P,b*W));Au=add(Au,mul(P,bu*W));Av=add(Av,mul(P,bv*W));Auv=add(Auv,mul(P,buv*W));w+=b*W;wu+=bu*W;wv+=bv*W;wuv+=buv*W;}}
  const X=mul(A,1/w);
  let du=mul(sub(Au,mul(X,wu)),1/w),dv=mul(sub(Av,mul(X,wv)),1/w);
  let P=X;
  // Outside the knot range: the ruled extension along the edge tangent, S + Su a + Sv b + Suv a b
  // (the model the converter assumes, EXP-086; flagged so the caller can say how much of the
  // reference rests on it). The derivatives are the extension's own.
  if(out){const a=u-uc,b=v-vc,Suv=mul(sub(sub(sub(Auv,mul(du,wv)),mul(dv,wu)),mul(X,wuv)),1/w);
    P=add(X,add(add(mul(du,a),mul(dv,b)),mul(Suv,a*b)));du=add(du,mul(Suv,b));dv=add(dv,mul(Suv,a));}
  return {p:P,du,dv,out,ext:out?[u-uc,v-vc]:null};
}
function curve(c,t){
  const n=c.ctrl.length-1,p=c.degree,U=c.knots;const t0=U[p],t1=U[n+1];const tc=Math.min(t1,Math.max(t0,t));
  const s=findSpan(n,p,tc,U),N=dersBasis(s,tc,p,1,U);let A=[0,0,0],Ad=[0,0,0],w=0,wd=0;
  for(let k=0;k<=p;k++){const i=s-p+k,W=c.weights?c.weights[i]:1;A=add(A,mul(c.ctrl[i],N[0][k]*W));Ad=add(Ad,mul(c.ctrl[i],N[1][k]*W));w+=N[0][k]*W;wd+=N[1][k]*W;}
  const X=mul(A,1/w);return {p:X,d:mul(sub(Ad,mul(X,wd)),1/w)};
}
module.exports={surf,curve,findSpan,dersBasis,add,sub,mul,dot,cross,norm,unit,dist};
