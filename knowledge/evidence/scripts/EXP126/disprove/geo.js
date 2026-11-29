// Independent geometry for the EXP126 disprove check. Written from The NURBS Book (A2.1, A2.3,
// A4.4), not from the converter's src/geom/eval.js. Only the parsed surface data (control points,
// weights, knots) comes from the converter's reader.
//
//   evalS(s, u, v, mode)  point and derivatives up to second order of a B-surface, extended past
//                         its knot range by `mode`:
//                           'ab'    edge: S + Sv b (tangent extension); corner: S + Su a + Sv b + Suv a b
//                           'noab'  edge as 'ab'; corner: S + Su a + Sv b
//                           'poly'  the end polynomial pieces carried on (no tangent extension)
//   offsetEval(s, d, u, v, mode)   S + d n, n = unit(Su x Sv), with first derivatives (exact,
//                         from the second derivatives of S)
//   newton(F, x0, h)      Newton with a central-difference Jacobian; F returns a residual array
'use strict';
const add=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]],sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const mul=(a,k)=>[a[0]*k,a[1]*k,a[2]*k],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm=a=>Math.sqrt(a[0]*a[0]+a[1]*a[1]+a[2]*a[2]),unit=a=>mul(a,1/norm(a)),dist=(a,b)=>norm(sub(a,b));

// A2.1, but the span is chosen from the interior spans only, so a parameter outside the range
// gets the end span (its polynomial carried on)
function findSpan(nc,p,u,U){
  if(u>=U[nc]){let k=nc-1;while(k>p&&U[k]===U[k+1])k--;return k;}
  if(u<=U[p]){let k=p;while(k<nc-1&&U[k]===U[k+1])k++;return k;}
  let lo=p,hi=nc;while(hi-lo>1){const m=(lo+hi)>>1;if(u<U[m])hi=m;else lo=m;}return lo;
}
// A2.3: ders[k][j] = k-th derivative of N_{span-p+j}
function dersBasis(span,u,p,n,U){
  const ndu=[...Array(p+1)].map(()=>new Array(p+1).fill(0)),left=new Array(p+1),right=new Array(p+1);
  ndu[0][0]=1;
  for(let j=1;j<=p;j++){left[j]=u-U[span+1-j];right[j]=U[span+j]-u;let saved=0;
    for(let r=0;r<j;r++){ndu[j][r]=right[r+1]+left[j-r];const temp=ndu[r][j-1]/ndu[j][r];ndu[r][j]=saved+right[r+1]*temp;saved=left[j-r]*temp;}
    ndu[j][j]=saved;}
  const ders=[...Array(n+1)].map(()=>new Array(p+1).fill(0));
  for(let j=0;j<=p;j++)ders[0][j]=ndu[j][p];
  const a=[new Array(p+1).fill(0),new Array(p+1).fill(0)];
  for(let r=0;r<=p;r++){let s1=0,s2=1;a[0][0]=1;
    for(let k=1;k<=n;k++){let d=0;const rk=r-k,pk=p-k;
      if(r>=k){a[s2][0]=a[s1][0]/ndu[pk+1][rk];d=a[s2][0]*ndu[rk][pk];}
      const j1=rk>=-1?1:-rk,j2=(r-1<=pk)?k-1:p-r;
      for(let j=j1;j<=j2;j++){a[s2][j]=(a[s1][j]-a[s1][j-1])/ndu[pk+1][rk+j];d+=a[s2][j]*ndu[rk+j][pk];}
      if(r<=pk){a[s2][k]=-a[s1][k-1]/ndu[pk+1][r];d+=a[s2][k]*ndu[r][pk];}
      ders[k][r]=d;const t=s1;s1=s2;s2=t;}}
  let r=p;for(let k=1;k<=n;k++){for(let j=0;j<=p;j++)ders[k][j]*=r;r*=(p-k);}
  return ders;
}
const binom=(n,k)=>{let r=1;for(let i=1;i<=k;i++)r=r*(n-k+i)/i;return r;};
// A3.6 + A4.4: SKL[k][l], k+l <= d, at (u,v) using the spans for (u,v) (polynomial continuation outside)
function surfDers(s,u,v,d){
  const nu=s.ctrl.length,nv=s.ctrl[0].length,p=s.du,q=s.dv;
  const su=findSpan(nu,p,u,s.ku),sv=findSpan(nv,q,v,s.kv);
  const Nu=dersBasis(su,u,p,Math.min(d,p),s.ku),Nv=dersBasis(sv,v,q,Math.min(d,q),s.kv);
  const A=[...Array(d+1)].map(()=>[...Array(d+1)].map(()=>[0,0,0])),W=[...Array(d+1)].map(()=>new Array(d+1).fill(0));
  for(let k=0;k<=Math.min(d,p);k++)for(let l=0;l<=Math.min(d-k,q);l++){
    let P=[0,0,0],w=0;
    for(let i=0;i<=p;i++)for(let j=0;j<=q;j++){const I=su-p+i,J=sv-q+j,ww=s.weights?s.weights[I][J]:1,f=Nu[k][i]*Nv[l][j]*ww,c=s.ctrl[I][J];
      P[0]+=c[0]*f;P[1]+=c[1]*f;P[2]+=c[2]*f;w+=f;}
    A[k][l]=P;W[k][l]=w;}
  const S=[...Array(d+1)].map(()=>new Array(d+1).fill(null));
  for(let k=0;k<=d;k++)for(let l=0;l<=d-k;l++){
    let v2=A[k][l].slice();
    for(let j=1;j<=l;j++)v2=sub(v2,mul(S[k][l-j],binom(l,j)*W[0][j]));
    for(let i=1;i<=k;i++){v2=sub(v2,mul(S[k-i][l],binom(k,i)*W[i][0]));
      let v3=[0,0,0];for(let j=1;j<=l;j++)v3=add(v3,mul(S[k-i][l-j],binom(l,j)*W[i][j]));v2=sub(v2,mul(v3,binom(k,i)));}
    S[k][l]=mul(v2,1/W[0][0]);}
  return S;
}
function range(s){return [[s.ku[s.du],s.ku[s.ctrl.length]],[s.kv[s.dv],s.kv[s.ctrl[0].length]]];}
// point and derivatives (up to second order) with the chosen extension
function evalS(s,u,v,mode){
  const [[u0,u1],[v0,v1]]=range(s);
  if(mode==='poly'||(u>=u0&&u<=u1&&v>=v0&&v<=v1)){const K=surfDers(s,u,v,2);return {p:K[0][0],su:K[1][0],sv:K[0][1],suu:K[2][0],suv:K[1][1],svv:K[0][2],out:!(u>=u0&&u<=u1&&v>=v0&&v<=v1)};}
  const uc=Math.min(u1,Math.max(u0,u)),vc=Math.min(v1,Math.max(v0,v)),a=u-uc,b=v-vc;
  const K=surfDers(s,uc,vc,3);
  const S=K[0][0],Su=K[1][0],Sv=K[0][1],Suu=K[2][0],Suv=K[1][1],Svv=K[0][2],Suuv=K[2][1],Suvv=K[1][2];
  if(a&&b){
    const cross_=mode==='ab'?1:0;
    return {p:add(add(S,add(mul(Su,a),mul(Sv,b))),mul(Suv,a*b*cross_)),su:add(Su,mul(Suv,b*cross_)),sv:add(Sv,mul(Suv,a*cross_)),suu:[0,0,0],suv:mul(Suv,cross_),svv:[0,0,0],out:'corner'};
  }
  if(b){ // v past its range: S(u,vc) + b Sv(u,vc)
    return {p:add(S,mul(Sv,b)),su:add(Su,mul(Suv,b)),sv:Sv,suu:add(Suu,mul(Suuv,b)),suv:Suv,svv:[0,0,0],out:'v'};}
  return {p:add(S,mul(Su,a)),su:Su,sv:add(Sv,mul(Suv,a)),suu:[0,0,0],suv:Suv,svv:add(Svv,mul(Suvv,a)),out:'u'};
}
// natural normal of the basis and the offset point S + d n with first derivatives
function offsetEval(s,d,u,v,mode){
  const e=evalS(s,u,v,mode),c=cross(e.su,e.sv),L=norm(c),n=mul(c,1/L);
  const dn=w=>{const P=sub(w,mul(n,dot(n,w)));return mul(P,1/L);};
  const nu=dn(add(cross(e.suu,e.sv),cross(e.su,e.suv))),nv=dn(add(cross(e.suv,e.sv),cross(e.su,e.svv)));
  return {p:add(e.p,mul(n,d)),su:add(e.su,mul(nu,d)),sv:add(e.sv,mul(nv,d)),n,base:e.p,out:e.out};
}
// small dense solve
function solve(A,b){const n=b.length,M=A.map((r,i)=>[...r,b[i]]);
  for(let c=0;c<n;c++){let piv=c;for(let r=c+1;r<n;r++)if(Math.abs(M[r][c])>Math.abs(M[piv][c]))piv=r;[M[c],M[piv]]=[M[piv],M[c]];
    if(!M[c][c])throw Error('singular');for(let r=c+1;r<n;r++){const f=M[r][c]/M[c][c];for(let k=c;k<=n;k++)M[r][k]-=f*M[c][k];}}
  const x=new Array(n);for(let r=n-1;r>=0;r--){let s=M[r][n];for(let k=r+1;k<n;k++)s-=M[r][k]*x[k];x[r]=s/M[r][r];}return x;}
// Newton with a central-difference Jacobian. h: per-variable step. Stops when the residual stops
// shrinking. Returns {x, res} (res = max |F| at x).
function newton(F,x0,h,maxIt){
  let x=x0.slice(),f=F(x),r=Math.max(...f.map(Math.abs));
  for(let it=0;it<(maxIt||60);it++){
    const J=f.map(()=>new Array(x.length).fill(0));
    for(let j=0;j<x.length;j++){const xp=x.slice(),xm=x.slice();xp[j]+=h[j];xm[j]-=h[j];const fp=F(xp),fm=F(xm);for(let i=0;i<f.length;i++)J[i][j]=(fp[i]-fm[i])/(2*h[j]);}
    let dx;try{dx=solve(J,f.map(z=>-z));}catch(e){break;}
    let lam=1,xn,fn,rn;
    for(let k=0;k<30;k++){xn=x.map((z,i)=>z+lam*dx[i]);fn=F(xn);rn=Math.max(...fn.map(Math.abs));if(rn<r||rn<1e-17)break;lam/=2;}
    if(!(rn<r)){break;}
    const moved=Math.max(...dx.map((z,i)=>Math.abs(z*lam)/h[i]));
    x=xn;f=fn;r=rn;
    if(r<1e-18||moved<1e-9)break;
  }
  return {x,res:r};
}
// foot of p on B-surface s: dense grid (over the range widened by `pad` of each side) then Newton
// on the gradient of |S - p|^2 with the exact Hessian. Returns {u,v,q,n,d,signed}.
function footS(s,p,mode,seed,pad){
  const [[u0,u1],[v0,v1]]=range(s);pad=pad||0;
  let best=seed;
  if(!best){best={u:u0,v:v0,d:Infinity};const G=80,a0=u0-pad*(u1-u0),a1=u1+pad*(u1-u0),b0=v0-pad*(v1-v0),b1=v1+pad*(v1-v0);
    for(let i=0;i<=G;i++)for(let j=0;j<=G;j++){const u=a0+(a1-a0)*i/G,v=b0+(b1-b0)*j/G,d=dist(evalS(s,u,v,mode).p,p);if(d<best.d)best={u,v,d};}}
  let u=best.u,v=best.v;
  for(let it=0;it<100;it++){
    const e=evalS(s,u,v,mode),r=sub(e.p,p);
    const g1=dot(r,e.su),g2=dot(r,e.sv);
    const H11=dot(e.su,e.su)+dot(r,e.suu),H12=dot(e.su,e.sv)+dot(r,e.suv),H22=dot(e.sv,e.sv)+dot(r,e.svv);
    let det=H11*H22-H12*H12,du,dv;
    if(H11>0&&det>0){du=-(H22*g1-H12*g2)/det;dv=-(H11*g2-H12*g1)/det;}
    else{const a=dot(e.su,e.su),b=dot(e.su,e.sv),c=dot(e.sv,e.sv),D=a*c-b*b;du=-(c*g1-b*g2)/D;dv=-(a*g2-b*g1)/D;}
    // backtrack on the distance, but once the point is settled to 1e-9 m sideways take the full
    // step: the distance can't resolve the last sideways error (its change is ~lat^2) and the
    // backtracking would stall there
    const lat0=Math.max(Math.abs(g1)/norm(e.su),Math.abs(g2)/norm(e.sv));
    let lam=1,f0=dot(r,r);
    if(lat0>1e-9)for(let k=0;k<40;k++){const e2=evalS(s,u+lam*du,v+lam*dv,mode),r2=sub(e2.p,p);if(dot(r2,r2)<=f0)break;lam/=2;}
    u+=lam*du;v+=lam*dv;
    if(lat0<1e-17||(Math.abs(lam*du)<1e-15*(u1-u0)&&Math.abs(lam*dv)<1e-15*(v1-v0)))break;
  }
  const e=evalS(s,u,v,mode),n=unit(cross(e.su,e.sv)),w=sub(p,e.p);
  const lat=Math.max(Math.abs(dot(w,unit(e.su))),Math.abs(dot(w,unit(e.sv))));
  return {u,v,q:e.p,n,d:norm(w),signed:dot(w,n),lat,out:e.out};
}
module.exports={add,sub,mul,dot,cross,norm,unit,dist,findSpan,dersBasis,surfDers,range,evalS,offsetEval,solve,newton,footS};
// B-spline curve point and first two derivatives (rational by the quotient rule), polynomial
// continuation outside the knot range
function curveDers(c,t){const n=c.ctrl.length,p=c.degree,sp=findSpan(n,p,t,c.knots),D=dersBasis(sp,t,p,Math.min(2,p),c.knots);
  const A=[[0,0,0],[0,0,0],[0,0,0]],W=[0,0,0];
  for(let k=0;k<=Math.min(2,p);k++)for(let j=0;j<=p;j++){const i=sp-p+j,w=c.weights?c.weights[i]:1,f=D[k][j]*w;A[k]=add(A[k],mul(c.ctrl[i],f));W[k]+=f;}
  const C0=mul(A[0],1/W[0]),C1=mul(sub(A[1],mul(C0,W[1])),1/W[0]),C2=mul(sub(sub(A[2],mul(C1,2*W[1])),mul(C0,W[2])),1/W[0]);
  return {p:C0,d:C1,dd:C2};}
const curveRange=c=>[c.knots[c.degree],c.knots[c.ctrl.length]];
// nearest point on a B-spline curve: dense samples then Newton, clamped to [a,b]
function curveFoot(c,X,a,b,seed){if(a===undefined)[a,b]=curveRange(c);
  let t=seed;if(t===undefined){let bd=Infinity;const M=2000;for(let i=0;i<=M;i++){const s=a+(b-a)*i/M,d=dist(curveDers(c,s).p,X);if(d<bd){bd=d;t=s;}}}
  for(let it=0;it<60;it++){const e=curveDers(c,t),w=sub(e.p,X),f=dot(w,e.d),fp=dot(e.d,e.d)+dot(w,e.dd);let nt=t-f/(fp>0?fp:dot(e.d,e.d));nt=Math.min(b,Math.max(a,nt));if(Math.abs(nt-t)<1e-16*(1+Math.abs(t))){t=nt;break;}t=nt;}
  const e=curveDers(c,t);return {t,d:dist(e.p,X),p:e.p,end:t<=a||t>=b};}
module.exports.curveDers=curveDers;module.exports.curveRange=curveRange;module.exports.curveFoot=curveFoot;
