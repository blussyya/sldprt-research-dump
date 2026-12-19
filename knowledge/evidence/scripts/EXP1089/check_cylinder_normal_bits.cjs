'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const [reader,reports,...roots]=process.argv.slice(2).map(s=>p.resolve(s));
const P=require(reader+'/src/parasolid/partition'),G=require(reader+'/src/geom/eval');
const {build}=require(reader+'/src/brep/native'),D=require(reader+'/src/display');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},wanted=new Map(),seen=new Set(),rows=[],issues={};
const tau=2*Math.PI,T=2e-8,angleTol=1e-4;
const mod=(x,n)=>((x%n)+n)%n,bump=(k,n=1)=>issues[k]=(issues[k]??0)+n;
for(const name of ['original','net']){
 const raw=execFileSync('xz',['-dc',p.join(reports,'checked-'+name+'.json.xz')],{maxBuffer:32*1024*1024});
 for(const r of JSON.parse(raw).rows){
  if(!r.checks.every(v=>v?.same)||r.checks.some(v=>v.observedAdded>1)||r.checks[0].n!==r.checks[1].n)continue;
  if(!wanted.has(r.file))wanted.set(r.file,new Map());
  wanted.get(r.file).set(r.face,{...r,group:name});
 }
}
function rings(f,m){
 const s=f.surface,Y=G.cross(s.a,s.x);
 const U=f.loops.map((l,k)=>{
  const fin=l.coedges[0],e=m.edges.get(fin.edge),c=e.curve.type==='trimmed'?e.curve.basis:e.curve;
  const level=G.dot(G.sub(c.c,s.p),s.a),phase=mod(Math.atan2(G.dot(c.x,Y),G.dot(c.x,s.x)),tau);
  return {k,level,phase,curve:c,finSense:fin.sense,edgeSense:e.sameSense,edgeNormal:Math.round(G.dot(c.n,s.a))};
 }).sort((a,b)=>a.level-b.level);
 return {Y,U};
}
function nearest(hit,q){
 const {s,n,Y,U,check}=hit,v=G.sub(q,s.p),h=G.dot(v,s.a),u=G.dot(v,s.x),w=G.dot(v,Y);
 if(Math.abs(Math.hypot(u,w)-s.r)>T)return null;
 const r=Math.abs(h-U[0].level)<=T?0:Math.abs(h-U[1].level)<=T?1:-1;
 if(r<0)return null;
 const a=mod(Math.atan2(w,u),tau), i=Math.round(a*n/tau), delta=Math.abs(a-(i*tau/n));
 if(delta<=angleTol)return [r,mod(i,n)];
 const g=Math.abs(Math.atan2(Math.sin(a-U[r].phase),Math.cos(a-U[r].phase)));
 if(g<=angleTol&&check[r].observedAdded===1)return [r,-1];
 return null;
}
function measureNormalBits(face,native,stations){
 if(face.stripLengths.length!==1||native.check.some(r=>r.observedAdded!==0))return null;
 if(face.normals.length!==stations.length*3)throw Error('normal count differs from the position count');
 const {s,n,Y}=native,side=native.f.sameSense?1:-1,round=Math.fround;
 const methods=['radial','canonicalZero','fraction','exactCardinals','wrapLowerAtEnd','wrapUpperAtEnd','unwrapped','signedUnwrapped'];
 const exact=Object.fromEntries(methods.map(k=>[k,0]));
 const checks={mismatchNotNearZero:0,maxComponentError:0,maxVectorDistance:0,seamPairs:0,differentSeams:0,
               trueSignZeroDifferences:0,sourceZeroSavedNonzero:0,sourceNonzeroSavedZero:0,bothNonzero:0};
 const first=stations[0][1],second=stations[1][1];
 const direction=mod(stations[2][1]-first,n)===1?1:-1;
 const ringShift=second===mod(first+1,n)?1:second===mod(first-1,n)?-1:0;
 const stationsSeen=new Map();
 const normal=(cos,sin)=>G.mul(G.add(G.mul(s.x,cos),G.mul(Y,sin)),side);
 const evaluate=theta=>normal(Math.cos(theta),Math.sin(theta));
 const canon=p=>p.map(x=>x===0?0:x);
 const cardinal=[[1,0],[0,1],[-1,0],[0,-1]];
 for(const [index,[ring,k]]of stations.entries()){
  if(k<0)throw Error('extra station in regular strip');
  const turn=Math.floor(index/2),angle=k*(tau/n),value=evaluate(angle);
  const unwrapped=(first+turn*direction+(index%2?ringShift:0))*(tau/n);
  const directlyCardinal=(4*k)%n===0?normal(...cardinal[4*k/n]):value;
  const stored=Array.from(face.normals.slice(index*3,index*3+3));
  const options=[value,canon(value),canon(evaluate(k/n*tau)),canon(directlyCardinal),
                 canon(evaluate(k===0&&turn===n?tau:angle)),canon(evaluate(k===0&&turn===n?-tau:angle)),
                 canon(evaluate(unwrapped)),canon(evaluate(first>n/2?unwrapped-tau:unwrapped))];
  for(const [i,p]of options.entries())exact[methods[i]]+=p.every((x,j)=>Object.is(round(x),stored[j]));
  const difference=value.map(round).flatMap((x,j)=>Object.is(x,stored[j])?[]:[[x,stored[j]]]);
  checks.mismatchNotNearZero+=difference.some(([x,y])=>Math.abs(x)>=1e-12||Math.abs(y)>=1e-12);
  checks.maxComponentError=Math.max(checks.maxComponentError,...difference.map(([x,y])=>Math.abs(x-y)));
  checks.maxVectorDistance=Math.max(checks.maxVectorDistance,G.dist(value,stored));
  for(const [j,x]of canon(value).map(round).entries()){
   const y=stored[j];
   if(Object.is(x,y))continue;
   if(x===0&&y===0)checks.trueSignZeroDifferences++;
   else if(x===0)checks.sourceZeroSavedNonzero++;
   else if(y===0)checks.sourceNonzeroSavedZero++;
   else checks.bothNonzero++;
  }
  const scope=ring*n+k;
  if(stationsSeen.has(scope)){
   const old=stationsSeen.get(scope);
   checks.seamPairs++;
   checks.differentSeams+=old.some((x,j)=>!Object.is(x,stored[j]));
  }
  stationsSeen.set(scope,stored);
 }
 return {exact,checks};
}
for(const root of roots)for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,rel)),key=createHash('sha256').update(raw).digest('hex');
 if(seen.has(key)||!wanted.has(key))continue;seen.add(key);
 const W=wanted.get(key),all=P.streams(raw,codec),native=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const sel=P.extractPrimary(raw,native,codec),parsed=P.assemble(native,sel.name,codec,{}).parsed,m=build(parsed);
 const rawAxes=new Map();
 for(const q of parsed.nodes)if(q.values.axis&&q.values.x_axis&&q.values.radius!==undefined){
  if(!rawAxes.has(q.values.node_id))rawAxes.set(q.values.node_id,[]);
  rawAxes.get(q.values.node_id).push(q.values);
 }
 const Q=m.faces.filter(f=>W.has(f.id)).map(f=>{
  const q=W.get(f.id);
  if(f.surface.type!=='cylinder'||f.surface.r!==q.r||f.loops.length!==2)throw Error('native cylinder witness');
  const forms=rawAxes.get(f.surface.node)??[];
  const R0=forms.find(w=>w.radius===f.surface.r&&w.pvec?.every((x,j)=>x===f.surface.p[j]));
  return {f,n:q.checks[0].n,s:f.surface,rawAxis:R0?.axis,rawX:R0?.x_axis,check:q.checks,code:q.code,group:q.group,...rings(f,m)};
 });
 const d=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate),local=new Set();
 for(const t of d.faces){
  if(t.vertexCount<18)continue;
  const at=i=>Array.from(t.vertices.slice(i*3,i*3+3));
  const pre=[at(0),at(1),at(2)],cands=[];
  for(const q of Q){
   if(pre.some(v=>nearest(q,v)===null))continue;
   const V=[];
   for(let i=0;i<t.vertexCount;i++){const k=nearest(q,at(i));if(!k)break;V.push(k);}
   if(V.length!==t.vertexCount)continue;
   const counts=[0,1].map(r=>new Set(V.filter(a=>a[0]===r).map(a=>a[1])).size);
   if(counts.some((n,i)=>n!==q.check[i].stored))continue;
   cands.push([q,V]);
  }
  if(cands.length!==1){if(cands.length>1)bump('ambiguous');continue;}
  const [q,V]=cands[0];
  if(local.has(q.f.id)){bump('duplicate');continue;}
  local.add(q.f.id);
  const normals=measureNormalBits(t,q,V);
  if(normals)rows.push({file:key,face:q.f.id,code:q.code,group:q.group,n:q.n,vertexCount:t.vertexCount,normalBits:normals});
 }
 bump('unmatchedFaces',W.size-local.size);
}
if(seen.size!==wanted.size)throw Error('missing files');
const summary={};
for(const group of ['all','original','net']){
 const chosen=rows.filter(r=>group==='all'||r.group===group),counts={},complete={},checks={},seams=[];
 for(const r of chosen){
  for(const [k,v]of Object.entries(r.normalBits.exact)){
   counts[k]=(counts[k]??0)+v;
   complete[k]=(complete[k]??0)+Number(v===r.vertexCount);
  }
  for(const [k,v]of Object.entries(r.normalBits.checks))
   checks[k]=k.startsWith('max')?Math.max(checks[k]??0,v):(checks[k]??0)+v;
  if(r.normalBits.checks.differentSeams){
   seams.push({file:r.file.slice(0,8),face:r.face,code:r.code,sectors:r.n,pairs:r.normalBits.checks.differentSeams});
  }
 }
 summary[group]={faces:chosen.length,vertices:chosen.reduce((n,r)=>n+r.vertexCount,0),counts,complete,checks,seams};
}
console.log(JSON.stringify({issues,summary},null,2));
