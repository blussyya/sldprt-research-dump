const result=[];
function shape(s,seen=new Set()){
 if(!s||seen.has(s))return null;seen.add(s);
 if(s.type==='offset')return ['offset',s.node,s.d,s.sense,shape(s.basis,seen)];
 if(s.type==='blendBound')return ['blendBound',s.node,s.boundary,shape(s.blend,seen)];
 if(s.type==='blend')return ['blend',s.node,s.blendType,s.range,s.senses,s.spine.type,s.surfaces.map(t=>shape(t,seen))];
 return [s.type,s.node,s.sense];
}
function test(e,c,M,O,P,r){
 const {dot,sub,add,mul,cross,dist}=G;
 const uv=p=>{const x=G.surfaceInverse(O,p);return [x.u,x.v];};
 const Q=w=>{const b=G.surfaceEval(O.basis,...w),n=G.unit(cross(b.du,b.dv));
  return [add(b.p,mul(n,O.d*O.basis.sense)),n];};
 const f=(w,a,b)=>{const [p,n]=Q(w);return dot(sub(add(p,mul(n,a*r)),P.p),P.n)-b*r;};
 if(!e.v?.every(v=>v!==null)||e.v[0]===e.v[1])return {failure:'missing finite vertices'};
 const V=e.v.map(v=>M.vertices.get(v).p), W=V.map(uv), toler=1e-9;
 const nativeError=Math.max(...W.map((w,i)=>dist(Q(w)[0],V[i])));
 const tests=[];
 for(const a of [-1,1])for(const b of [-1,1])tests.push({a,b,err:Math.max(...W.map(w=>Math.abs(f(w,a,b))))});
 const H=tests.filter(t=>t.err<toler);
 if(nativeError>toler||H.length!==1)return {failure:'vertex sign or inversion',nativeError,tests};
 const {a,b}=H[0],i=Math.abs(W[1][0]-W[0][0])>=Math.abs(W[1][1]-W[0][1])?0:1,j=1-i;
 let v=W[0][j],minDerivative=Infinity,maxEquation=0,maxStep=0,last=null;const Z=[];
 const addW=(t,v)=>i===0?[t,v]:[v,t];
 for(let k=0;k<=128;k++){
  const t=W[0][i]+(W[1][i]-W[0][i])*k/128;
  let k2=0;
  for(;k2<20;k2++){
   const p=addW(t,v),z=f(p,a,b),d=(f(addW(t,v+1e-6),a,b)-f(addW(t,v-1e-6),a,b))/(2e-6);
   if(!Number.isFinite(d)||Math.abs(d)<1e-8)return {failure:'singular section',nativeError,tests};
   if(Math.abs(z)<1e-14){minDerivative=Math.min(minDerivative,Math.abs(d));maxEquation=Math.max(maxEquation,Math.abs(z));break;}
   v-=z/d;
  }
  if(k2===20)return {failure:'section convergence',nativeError,tests};
  const q=Q(addW(t,v))[0];
  if(last)maxStep=Math.max(maxStep,dist(last,q));
  last=q;Z.push(v);
 }
 const lastError=dist(last,V[1]);
 const witnesses=c.chart.map(p=>{const w=uv(p);return {offset:dist(Q(w)[0],p),equation:Math.abs(f(w,a,b)),parameter:w[i]};});
 const low=Math.min(W[0][i],W[1][i]),high=Math.max(W[0][i],W[1][i]);
 const expected=V[0],span=W[1][i]-W[0][i];let matched=0,maxChartTrace=0;
 for(const p of c.chart){
  const t=uv(p)[i], z=(t-W[0][i])/span*128;
  if(z<0||z>128)continue;
  const k=Math.min(127,Math.floor(z)),u=z-k;
  let w=Z[k]*(1-u)+Z[k+1]*u;
  for(let loop=0;loop<12;loop++){
   const q=addW(t,w),err=f(q,a,b),d=(f(addW(t,w+1e-6),a,b)-f(addW(t,w-1e-6),a,b))/(2e-6);
   if(Math.abs(err)<1e-14){maxChartTrace=Math.max(maxChartTrace,dist(Q(q)[0],p));matched++;break;}
   if(!Number.isFinite(d)||Math.abs(d)<1e-8)break;
   w-=err/d;
  }
 }
 return {matched,maxChartTrace,nativeError,lastError,tests,minDerivative,maxEquation,maxStep,chart:witnesses.length,
         outsideFinite:witnesses.filter(q=>q.parameter<low-1e-7||q.parameter>high+1e-7).length,
         maxChartEquation:Math.max(...witnesses.map(x=>x.equation)),maxChartOffset:Math.max(...witnesses.map(x=>x.offset))};
}
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h); if(!q||q.group!==group)continue;
 proof.delete(h);const M=graph(raw,q),records=[];
 const N=new Map(M.sourceParsed.nodes.map(x=>[x.index,x]));
 for(const e of M.edges.values()){
  let c=e.curve;while(c.type==='trimmed')c=c.basis; if(c.type!=='intersection'||c.surfaces.map(s=>s.type).sort().join('/')!=='blendBound/offset')continue;
  const r=c.surfaces.find(s=>s.type==='blendBound'), B=r.blend;
  const rawBound=M.sourceParsed.nodes.filter(x=>x.name==='BLEND_BOUND'&&x.values.node_id===r.node&&N.get(x.values.blend)?.values.node_id===B.node);
  const rawOwner=M.sourceParsed.nodes.filter(x=>x.name==='BLENDED_EDGE'&&x.values.node_id===B.node);
  const adj=M.faces.flatMap(f=>f.loops.flatMap(l=>l.coedges.filter(k=>k.edge===e.id).map(k=>[f.id,f.surface.node,f.surface.type,k.sense])));
  const O=c.surfaces.find(x=>x.type==='offset'),P=B.surfaces.find(x=>x.type==='plane'),r0=Math.abs(B.range[0]);
  const trial=O.basis.type==='bspline'&&P&&B.surfaces.includes(O)&&r0===Math.abs(B.range[1])?test(e,c,M,O,P,r0):null;
  records.push({trial,edge:e.id,source:c.surfaces.map(s=>shape(s)),limits:[c.start?.type,c.end?.type],chart:c.chart.length,vertices:!!e.v,adj,
     rawBoundary:rawBound.map(x=>x.values.boundary),rawBackref:rawOwner.map(x=>x.values.boundary.map(p=>N.get(p)?.values.node_id??null))});
 }
 if(records.length)result.push({h,group,code:q.code,records});
}
console.log(JSON.stringify({parts:result.sort((a,b)=>a.h.localeCompare(b.h)),unmatched:proof.size}));
