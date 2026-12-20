function f(s,p){const v=G.sub(p,s.c??s.p),z=G.dot(v,s.a),d=G.sub(v,G.mul(s.a,z)),r=G.norm(d),u=G.mul(d,1/r);if(s.type==='cylinder')return [r-s.r,u];const k=G.add(G.mul(u,r-s.R),G.mul(s.a,z)),w=G.norm(k);return [w-s.r,G.mul(k,1/w)];}
const {dot,sub,add,mul,cross,norm,dist}=G;
function project(S,p,t){let q=p;for(let i=0;i<16;i++){const [[x,u],[y,v]]=S.map(s=>f(s,q)),z=dot(sub(q,p),t),a=cross(v,t),b=cross(t,u),c=cross(u,v),d=dot(u,a);if(!(Math.abs(d)>1e-7))return null;if(Math.max(Math.abs(x),Math.abs(y),Math.abs(z))<5e-16)return q;q=sub(q,mul(add(add(mul(a,x),mul(b,y)),mul(c,z)),1/d));}return null;}
function tangent(S,p){const t=cross(...S.map(s=>f(s,p)[1])),k=norm(t);return k>1e-7?mul(t,1/k):null;}
function near(p,L){let d=Infinity,j=null;for(let i=1;i<L.length;i++){const a=L[i-1],v=sub(L[i],a),n=dot(v,v),t=n?Math.min(1,Math.max(0,dot(sub(p,a),v)/n)):0,q=dist(p,add(a,mul(v,t)));if(q<d){d=q;j=i-1+t;}}return [d,j];}
const chordLimit=+(process.env.TRIM_CHORD_METRES??2e-8);
function special(S,a,b,sign,cap){
 const t0=tangent(S,a);if(!t0)return {failure:'source L'};
 let t=mul(t0,sign),p=a;const L=[a];let steps=0,maxMid=0;
 const scale=Math.min(...S.map(s=>s.r))/45;let h=scale;
 for(;steps<120000;steps++){
  const off=sub(b,p),gap=norm(off),direction=dot(off,t);
  if(gap<=cap&&direction>0.96*gap){L.push(b);return {L,steps,maxMid,terminalMetres:gap,terminalCos:direction/gap};}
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
function supportBound(s,a,b){
 const L=dist(a,b),p=mul(add(a,b),0.5),o=s.c??s.p,v=sub(p,o),z=dot(v,s.a),rho=norm(sub(v,mul(s.a,z)));
 const lowerRadial=rho-L/2;
 const lowerMinor=s.type==='torus'?Math.hypot(rho-s.R,z)-L/2:Infinity;
 if(!(Math.min(lowerRadial,lowerMinor)>0))return null;
 const H=Math.max(1/lowerRadial,1/lowerMinor);
 const endpoint=Math.max(Math.abs(f(s,a)[0]),Math.abs(f(s,b)[0]));
 const sag=H*L*L/8;
 // Numerical allowance for normalized f64 frames, not interval arithmetic.
 const roundoff=128*Number.EPSILON*Math.max(norm(a),norm(b),norm(o),s.r,s.R??0);
 return {endpoint,sag,roundoff,bound:endpoint+sag+roundoff};
}
function bits(x){const b=Buffer.alloc(8);b.writeDoubleLE(x);return b.toString("hex");}
function inspect(e,M){
 const c=e.curve,S=c.surfaces;
 if(!c.start?.p||!c.end?.p||[c.start.type,c.end.type].sort().join('/')!=='L/T')return null;
 const reverse=c.start.type==='T',a=reverse?c.end.p:c.start.p,b=reverse?c.start.p:c.end.p;
 const v=e.v?.map(i=>M.vertices.get(i));if(v&&!e.sameSense)v.reverse();if(v&&reverse)v.reverse();
 if(!v?.every(Boolean))return {failure:'missing vertex'};
 const expected=S.reduce((n,s)=>n*s.sense,1)*(reverse?-1:1);
 let cap=1e-8,r=special(S,a,b,expected,cap),firstFailure=null;
 if(!r.L){firstFailure=r.failure;cap=3e-8;r=special(S,a,b,expected,cap);}
 if(!r.L)return {firstFailure,failure:r.failure};
 const last=r.L.at(-2),exact=v[1].p,newL=[...r.L.slice(0,-1),exact],J=v.map(x=>near(x.p,newL));
 const tolerances={vertex:v[1].tolerance,edge:e.tolerance};
 const source=M.sourceParsed?.nodes??[], lookup=new Map(source.map(n=>[n.index,n]));
 const matches=source.filter(n=>n.type===16&&n.values.node_id===e.id&&lookup.get(n.values.curve)?.values.node_id===c.node);
 const owner=matches.length===1?lookup.get(matches[0].values.owner):null;
 if(owner?.type===12)tolerances.body=owner.values.res_linear;
 const support=S.map(s=>supportBound(s,last,exact));
 return {last:last.map(bits),vertex:exact.map(bits),resolution:bits(tolerances.body),reverse,firstFailure,cap,terminalMetres:dist(last,exact),limitToNativeMetres:dist(b,exact),J,
         tolerances,uniqueOwner:owner?.type===12,support,
         mixedSupportResidual:Math.max(...S.map(s=>Math.abs(f(s,exact)[0]))),
         exactVertexUsed:newL.at(-1)===exact};
}
const result=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);const M=graph(raw,q),rows=[];for(const e of M.edges.values()){const c=e.curve;if(c.type==='intersection'&&c.surfaces.map(s=>s.type).sort().join('/')==='cylinder/torus'){const r=inspect(e,M);if(r)rows.push({edge:e.id,curve:c.node,...r});}}if(rows.length)result.push({h,group,code:q.code,rows});}console.log(JSON.stringify({chordLimitMetres:chordLimit,unmatchedFixtureHashes:proof.size,parts:result.sort((a,b)=>a.h.localeCompare(b.h))}));
