function f(s,p){const v=G.sub(p,s.c??s.p),z=G.dot(v,s.a),d=G.sub(v,G.mul(s.a,z)),r=G.norm(d),u=G.mul(d,1/r);if(s.type==='cylinder')return [r-s.r,u];const k=G.add(G.mul(u,r-s.R),G.mul(s.a,z)),w=G.norm(k);return [w-s.r,G.mul(k,1/w)];}
const {dot,sub,add,mul,cross,norm,dist}=G;
function project(S,p,t){let q=p;for(let i=0;i<16;i++){const [[x,u],[y,v]]=S.map(s=>f(s,q)),z=dot(sub(q,p),t),a=cross(v,t),b=cross(t,u),c=cross(u,v),d=dot(u,a);if(!(Math.abs(d)>1e-7))return null;if(Math.max(Math.abs(x),Math.abs(y),Math.abs(z))<5e-16)return q;q=sub(q,mul(add(add(mul(a,x),mul(b,y)),mul(c,z)),1/d));}return null;}
function tangent(S,p){const t=cross(...S.map(s=>f(s,p)[1])),k=norm(t);return k>1e-7?mul(t,1/k):null;}
function near(p,L){let d=Infinity,j=null;for(let i=1;i<L.length;i++){const a=L[i-1],v=sub(L[i],a),n=dot(v,v),t=n?Math.min(1,Math.max(0,dot(sub(p,a),v)/n)):0,q=dist(p,add(a,mul(v,t)));if(q<d){d=q;j=i-1+t;}}return [d,j];}
const chordLimit=+(process.env.TRIM_CHORD_METRES??2e-8);
function cut(S,L,v){
 const [chordMetres,at]=near(v.p,L),i=Math.min(L.length-2,Math.floor(at)),u=at-i,a=L[i],b=L[i+1],seed=add(a,mul(sub(b,a),u));
 let q=seed;
 for(let k=0;k<8;k++){
  const t=tangent(S,q);if(!t){
   const N=S.map(s=>f(s,v.p)[1]),ptSupport=Math.max(...S.map(s=>Math.abs(f(s,v.p)[0])));
   return {at,chordMetres,vertexSupportMetres:ptSupport,vertexGradientCross:norm(cross(...N)),
           limitMetres:[dist(v.p,L[0]),dist(v.p,L.at(-1))],failure:'singular end projection'};
  }
  const r=project(S,v.p,t);if(!r||dist(r,seed)>Math.max(2*chordMetres,1e-9))return {at,chordMetres,failure:'local projection left neighborhood'};
  if(dist(q,r)<1e-14){q=r;break;}q=r;
 }
 let s=0,total=0;for(let k=1;k<L.length;k++){const d=dist(L[k-1],L[k]);total+=d;s+=Math.max(0,Math.min(1,at-k+1))*d;}
 const t=tangent(S,q),anchor=q,nearest=near(q,L);
 const clamp=at===0||at===L.length-1;
 const proof={at,arcMetres:s,totalMetres:total,clamp,chordMetres,snapMetres:dist(v.p,anchor),
    tangentResidualMetres:t?Math.abs(dot(sub(v.p,anchor),t)):null,
    supportMetres:Math.max(...S.map(k=>Math.abs(f(k,q)[0]))),
    limitMetres:[dist(v.p,L[0]),dist(v.p,L.at(-1))],curvePointToTraceMetres:nearest[0]};
 return proof;
}
function special(S,a,b,sign){
 const t0=tangent(S,a);if(!t0)return {failure:'source L'};
 let t=mul(t0,sign),p=a;const L=[a];let steps=0,maxMid=0;
 const scale=Math.min(...S.map(s=>s.r))/45;let h=scale;
 for(;steps<120000;steps++){
  const off=sub(b,p),gap=norm(off),direction=dot(off,t);
  if(gap<=Math.max(3e-8,2*chordLimit)&&direction>0.96*gap){L.push(b);return {L,steps,maxMid,terminalMetres:gap,terminalCos:direction/gap};}
  h=Math.min(h,gap/4);
  const q=project(S,add(p,mul(t,h)),t),n=q&&tangent(S,q),m=q&&mul(add(p,q),0.5),z=m&&project(S,m,t);
  if(!n||!z||dist(p,q)>1.15*h||dist(z,m)>chordLimit){h*=0.5;if(h<1e-12)return {failure:'step floor',near:gap};continue;}
  if(L.length>10&&near(a,[p,q])[0]<=5e-8)return {failure:'return to L'};
  maxMid=Math.max(maxMid,dist(z,m));L.push(q);p=q;t=mul(n,dot(n,t)>=0?1:-1);
  h=Math.min(scale,h*1.12);
 }
 return {failure:'step count'};
}
function differenceHessian(S,p,u,v){
 const N=S.map(s=>f(s,p)[1]),sgn=Math.sign(dot(...N));
 return S.reduce((sum,s,i)=>{
  const r=sub(p,s.c??s.p),z=dot(r,s.a),d=sub(r,mul(s.a,z)),rho=norm(d),uR=mul(d,1/rho),w=cross(s.a,uR),n=N[i];
  const k=s.type==='cylinder'?1/rho:dot(n,uR)/rho;
  const shape=k*dot(u,w)*dot(v,w);
  const m=cross(w,n),meridian=s.type==='torus'?dot(u,m)*dot(v,m)/(s.r+f(s,p)[0]):0;
  return sum+(i?-sgn:1)*(shape+meridian);
 },0);
}
function asymptote(S,p){
 const n=f(S[0],p)[1],a=G.unit(cross(n,Math.abs(n[0])<0.8?[1,0,0]:[0,1,0])),b=cross(n,a);
 const A=differenceHessian(S,p,a,a),B=differenceHessian(S,p,a,b),D=differenceHessian(S,p,b,b),d=Math.hypot(A-D,2*B);
 return [(A+D-d)/2,(A+D+d)/2];
}
function inspect(e,M){
 const c=e.curve,S=c.surfaces;if(!c.start?.p||!c.end?.p||[c.start.type,c.end.type].sort().join('/')!=='L/T')return null;
 const reverse=c.start.type==='T',A=reverse?c.end.p:c.start.p,B=reverse?c.start.p:c.end.p;
 const v=e.v?.map(i=>M.vertices.get(i));if(v&&!e.sameSense)v.reverse();if(v&&reverse)v.reverse();
 const expected=S.reduce((n,s)=>n*s.sense,1)*(reverse?-1:1);
 const eigen=asymptote(S,B),W=[expected,-expected].map(sign=>{
  const r=special(S,A,B,sign);if(!r.L)return {sign,...r};const {L,...s}=r;
  const J=v?.every(Boolean)?v.map(x=>near(x.p,L)):null;
  const terminal=G.unit(sub(B,L.at(-2))), h=differenceHessian(S,B,terminal,terminal), scaledNull=Math.abs(h)/Math.max(...eigen.map(Math.abs));
  const polylineLength=L.slice(1).reduce((sum,p,i)=>sum+dist(p,L[i]),0);
  return {sign,...s,L,J,cutEdges:v?.every(Boolean)?v.map(x=>cut(S,L,x)):null,polylineLength,scaledNull,valid:!!(J&&J[0][1]<J[1][1]&&J.every(([d],i)=>d<=Math.max(5e-7,v[i].tolerance||0))),maxSupport:Math.max(...L.map(p=>Math.max(...S.map(s=>Math.abs(f(s,p)[0])))))};
 });
 const chosen=W[0].valid??false;
 return {expected,chosen,eigen,reverse,tangentCross:norm(cross(...S.map(s=>f(s,B)[1]))),W:W.map(({L,...r})=>{
   if(!L)return r;const w=(reverse?c.chart.slice().reverse():c.chart).map(p=>near(p,L));
   return {...r,chartN:w.length, maxInterior:w.length>2?Math.max(...w.slice(1,-1).map(x=>x[0])):null,maxWitness:w.length?Math.max(...w.map(x=>x[0])):null,witnessOrdered:w.every((x,i)=>!i||w[i-1][1]<x[1])};
 })};
}
const result=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);const M=graph(raw,q),rows=[];for(const e of M.edges.values()){const c=e.curve;if(c.type==='intersection'&&c.surfaces.map(s=>s.type).sort().join('/')==='cylinder/torus'){const r=inspect(e,M);if(r && e.id===3137 && h.startsWith('678a73af'))rows.push({edge:e.id,curve:c.node,...r});}}if(rows.length)result.push({h,group,code:q.code,rows});}console.log(JSON.stringify({chordLimitMetres:chordLimit,unmatchedFixtureHashes:proof.size,parts:result.sort((a,b)=>a.h.localeCompare(b.h))}));
