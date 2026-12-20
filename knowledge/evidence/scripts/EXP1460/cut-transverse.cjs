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
function trace(S,A,B,sgn){const u=tangent(S,A),v=tangent(S,B),a=u&&project(S,A,u),b=v&&project(S,B,v);if(!a||!b||Math.max(dist(a,A),dist(b,B))>1e-7)return 'limit residual';if(dist(a,b)<1e-9)return 'coincident limits';const step=Math.min(...S.map(x=>x.r))/40,L=[a];let p=a,t=mul(u,sgn),h=step,max=0;for(let i=0;i<120000;i++){const q=project(S,add(p,mul(t,h)),t),n=q&&tangent(S,q),m=q&&mul(add(p,q),0.5),z=m&&project(S,m,t);if(!n||!z||dist(p,q)>1.15*h||dist(z,m)>chordLimit){h*=0.5;if(h<step/1024)return 'step floor';continue;}max=Math.max(max,dist(z,m));const hit=near(b,[p,q]);if(hit[0]<=5e-8&&hit[1]>0){L.push(b);return {L,max,endpointCorrection:[dist(a,A),dist(b,B)],maxSupport:Math.max(...L.map(p=>Math.max(...S.map(s=>Math.abs(f(s,p)[0])))))};}if(L.length>10&&near(a,[p,q])[0]<=5e-8)return 'returned to start';L.push(q);p=q;t=mul(n,dot(n,t)>=0?1:-1);h=Math.min(step,h*1.12);}return 'step count';}
function inspect(e,M){const c=e.curve,S=c.surfaces;if(!c.start?.p||!c.end?.p)return {missingLimits:true};const v=e.v?.map(i=>M.vertices.get(i));if(v&&!e.sameSense)v.reverse();const rr=[1,-1].map(sign=>{const r=trace(S,c.start.p,c.end.p,sign);if(typeof r==='string')return {sign,failure:r};const {L,max,maxSupport,endpointCorrection}=r,cutEdges=v?.every(Boolean)?v.map(x=>cut(S,L,x)):null,J=v?.every(Boolean)?v.map(x=>near(x.p,L)):null;return {L,sign,max,maxSupport,endpointCorrection,J,cutEdges,valid:!!(J&&J[0][1]<J[1][1]&&J.every(([d],i)=>d<=Math.max(5e-7,v[i].tolerance||0))),sense:sign*S.reduce((n,s)=>n*s.sense,1)};});const hits=rr.filter(x=>x.valid);
const orientation=rr.find(r=>r.sense===1&&r.valid)?.sign??null;
const W=rr.map(({L,...r})=>{if(!L)return r;const witness=c.chart.map(p=>near(p,L));return {...r,steps:L.length,maxWitness:witness.length?Math.max(...witness.map(x=>x[0])):null,witnessN:witness.length,witnessOrdered:witness.every((x,i)=>!i||witness[i-1][1]<x[1])};});
return {orientation,selected:hits.length===1?hits[0].sign:null,coincidentVertices:v?.every(Boolean)?dist(v[0].p,v[1].p)<1e-9:null,limitTypes:[c.start.type,c.end.type],limitResiduals:[c.start.p,c.end.p].map(p=>Math.max(...S.map(s=>Math.abs(f(s,p)[0])))),witnessN:c.chart.length,W};}
const result=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);const M=graph(raw,q),rows=[];for(const e of M.edges.values()){const c=e.curve;if(c.type==='intersection'&&c.surfaces.map(s=>s.type).sort().join('/')==='cylinder/torus')rows.push({edge:e.id,curve:c.node,...inspect(e,M)});}if(rows.length)result.push({h,group,code:q.code,rows});}console.log(JSON.stringify({chordLimitMetres:chordLimit,unmatchedFixtureHashes:proof.size,parts:result.sort((a,b)=>a.h.localeCompare(b.h))}));
