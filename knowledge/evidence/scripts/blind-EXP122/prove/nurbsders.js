// Own exact derivatives of a rational B-spline surface (NURBS Book A2.3 dersBasisFuns + A4.4),
// with the knot span held fixed so the span's polynomial carries on past the knot range.
'use strict';
function ders(U,p,k,t,n){ // basis functions k-p..k and derivatives up to n at t on span k
  const ndu=[...Array(p+1)].map(()=>new Array(p+1).fill(0)),left=[0],right=[0];ndu[0][0]=1;
  for(let j=1;j<=p;j++){left[j]=t-U[k+1-j];right[j]=U[k+j]-t;let saved=0;
    for(let r=0;r<j;r++){ndu[j][r]=right[r+1]+left[j-r];const temp=ndu[r][j-1]/ndu[j][r];ndu[r][j]=saved+right[r+1]*temp;saved=left[j-r]*temp;}ndu[j][j]=saved;}
  const D=[...Array(n+1)].map(()=>new Array(p+1).fill(0));for(let j=0;j<=p;j++)D[0][j]=ndu[j][p];
  for(let r=0;r<=p;r++){let s1=0,s2=1;const a=[new Array(p+1).fill(0),new Array(p+1).fill(0)];a[0][0]=1;
    for(let kk=1;kk<=n;kk++){let d=0;const rk=r-kk,pk=p-kk;
      if(r>=kk){a[s2][0]=a[s1][0]/ndu[pk+1][rk];d=a[s2][0]*ndu[rk][pk];}
      const j1=rk>=-1?1:-rk,j2=(r-1<=pk)?kk-1:p-r;
      for(let j=j1;j<=j2;j++){a[s2][j]=(a[s1][j]-a[s1][j-1])/ndu[pk+1][rk+j];d+=a[s2][j]*ndu[rk+j][pk];}
      if(r<=pk){a[s2][kk]=-a[s1][kk-1]/ndu[pk+1][r];d+=a[s2][kk]*ndu[r][pk];}
      D[kk][r]=d;const tmp=s1;s1=s2;s2=tmp;}}
  let r=p;for(let kk=1;kk<=n;kk++){for(let j=0;j<=p;j++)D[kk][j]*=r;r*=(p-kk);}
  return D;}
function spanIn(U,p,nCtrl,t){const lo=U[p],hi=U[nCtrl];const x=Math.min(hi,Math.max(lo,t));let k=p;while(k<nCtrl-1&&x>=U[k+1])k++;while(k>p&&U[k]===U[k+1])k--;return k;}
const binom=(n,k)=>{let r=1;for(let i=1;i<=k;i++)r=r*(n-k+i)/i;return r;};
// SKL[k][l] = d^(k+l) S / du^k dv^l, k<=du, l<=dv orders requested
function surfDers(s,u,v,du,dv){
  const nu=s.ctrl.length,nv=s.ctrl[0].length,ku=spanIn(s.ku,s.du,nu,u),kv=spanIn(s.kv,s.dv,nv,v);
  const Nu=ders(s.ku,s.du,ku,u,du),Nv=ders(s.kv,s.dv,kv,v,dv);
  const Aw=[...Array(du+1)].map(()=>[...Array(dv+1)].map(()=>[0,0,0,0]));
  for(let k=0;k<=du;k++)for(let l=0;l<=dv;l++){const acc=[0,0,0,0];
    for(let a=0;a<=s.du;a++)for(let b=0;b<=s.dv;b++){const i=ku-s.du+a,j=kv-s.dv+b,w=s.weights?s.weights[i][j]:1,P=s.ctrl[i][j],f=Nu[k][a]*Nv[l][b];
      acc[0]+=P[0]*w*f;acc[1]+=P[1]*w*f;acc[2]+=P[2]*w*f;acc[3]+=w*f;}Aw[k][l]=acc;}
  const SKL=[...Array(du+1)].map(()=>new Array(dv+1));
  for(let k=0;k<=du;k++)for(let l=0;l<=dv;l++){let v3=Aw[k][l].slice(0,3);
    for(let j=1;j<=l;j++){const c=binom(l,j)*Aw[0][j][3];v3=v3.map((x,d)=>x-c*SKL[k][l-j][d]);}
    for(let i=1;i<=k;i++){const c=binom(k,i)*Aw[i][0][3];v3=v3.map((x,d)=>x-c*SKL[k-i][l][d]);
      let v2=[0,0,0];for(let j=1;j<=l;j++){const c2=binom(l,j)*Aw[i][j][3];v2=v2.map((x,d)=>x+c2*SKL[k-i][l-j][d]);}v3=v3.map((x,d)=>x-binom(k,i)*v2[d]);}
    SKL[k][l]=v3.map(x=>x/Aw[0][0][3]);}
  return SKL;}
module.exports={surfDers};
