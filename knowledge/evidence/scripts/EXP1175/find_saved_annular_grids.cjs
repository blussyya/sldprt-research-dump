'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,source,annuli]=process.argv.slice(2).map(x=>p.resolve(x));
const D=require(reader+'/src/display'),G=require(reader+'/src/geom/eval');
const tau=2*Math.PI, angTol=4e-5, W=new Map(),C={},R=[];
const Plus=(o,k,d=1)=>{o[k]=(o[k]??0)+d;};
const proof=new Map(JSON.parse(fs.readFileSync(annuli)).report.map(q=>[[q.file,q.stream,q.at].join(':'),q]));
for(const a of JSON.parse(fs.readFileSync(source)).rows){
 const q=proof.get([a.file,a.stream,a.at].join(':'));
 if(q?.matches.length!==1)continue;
 const b=q.matches[0];
 if(!W.has(a.file))W.set(a.file,[]);
 W.get(a.file).push({...a,...{face:b.shoulderFace,displayId:b.shoulderDisplayId??b.shoulderFace}});
}
const wrap=t=>(t%tau+tau)%tau;
function groups(a){
 const rows=a.sort((x,y)=>x-y),U=[];
 for(const v of rows)if(!U.length||v-U.at(-1)>angTol)U.push(v);
 if(U.length>1&&U[0]+tau-U.at(-1)<=angTol)U.pop();
 return U;
}
function isRegular(a){
 if(a.length<3)return null;
 const step=tau/a.length,err=Math.max(...a.map((v,j)=>Math.abs(v-a[0]-j*step)));
 return {count:a.length,errorRad:err,regular:err<=angTol};
}
function candidate(q,F){
 const n=G.unit(q.normal),u1=G.cross(n,[1,0,0]),u=G.unit(G.norm(u1)>.1?u1:G.cross(n,[0,1,0])),v=G.cross(n,u);
 const rows=[],inner=[],outer=[];
 let level=0,worst=0;
 for(let j=0;j<F.vertices.length;j+=3){
  const p=Array.from(F.vertices.slice(j,j+3)),d=G.sub(p,q.center),r=Math.hypot(G.dot(d,u),G.dot(d,v));
  const tol=Math.max(2e-9,2e-7*Math.max(...p.map(Math.abs)),q.outer*3e-5);
  const h=Math.abs(G.dot(d,n));
  if(h>tol)return;
  const i=Math.abs(r-q.inner),o=Math.abs(r-q.outer);
  if(Math.min(i,o)>tol||Math.abs(i-o)<tol)return;
  const which=i<o?0:1,angle=wrap(Math.atan2(G.dot(d,v),G.dot(d,u)));
  (which===0?inner:outer).push(angle);rows.push({p,which,angle});
  level=Math.max(level,h);worst=Math.max(worst,Math.min(i,o));
 }
 const I=groups(inner),O=groups(outer),innerGrid=isRegular(I),outerGrid=isRegular(O);
 if(!innerGrid||!outerGrid)return;
 let mixed=0,same=0,positive=0,negative=0,degenerate=0;
 const T=F.triangleIndices;
 for(let j=0;j<T.length;j+=3){
  const a=rows[T[j]],b=rows[T[j+1]],c=rows[T[j+2]];
  if(!a||!b||!c)return;
  const area=G.dot(G.cross(G.sub(b.p,a.p),G.sub(c.p,a.p)),n);
  if(Math.abs(area)<1e-20)degenerate++;
  else if(area>0)positive++;
  else negative++;
  if(a.which===b.which&&a.which===c.which)same++;
  else mixed++;
 }
 const n0=I.length,n1=O.length,rel=I[0]-O[0],step=tau/n1;
 const phaseGap=n0===n1?Math.abs(rel-step*Math.round(rel/step)):null;
 return {innerGrid,outerGrid,phaseGap,positive,negative,degenerate,mixed,same,levelErrorMetres:level,
              radiusErrorMetres:worst,stripLengths:[...F.stripLengths],triangles:T.length/3};
}
for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,name)),h=createHash('sha256').update(b).digest('hex').slice(0,8),Q=W.get(h);
 if(!Q)continue;
 W.delete(h);
 const result=D.parseSLDPRT(b,z.inflateRawSync,z.inflateSync);
 for(const q of Q){
  Plus(C,'sourceAnnuli');
  const tests=[];
  let labels=0;
  const found=[];
  for(const [i,f]of (result.faces??[]).entries()){
   const sameId=f.metadata&&f.metadata.rawId===q.displayId;
   if(sameId)labels++;
   const d=candidate(q,f);
   if(d)found.push({displayIndex:i,sameId:!!sameId,...d});
  }
  const tagged=found.filter(f=>f.sameId);
  tests.push(...(tagged.length?tagged:found));
  if(result.faces?.length)Plus(C,'cacheHasFaces');
  if(result.faces?.some(f=>f.metadata))Plus(C,'cacheHasMetadata');
  if(tests.length===1&&!tests[0].sameId)Plus(C,'geometryOnlyMatch');
  if(labels)Plus(C,'cachedIdAppears');
  if(tests.length===1){
   Plus(C,'oneDisplayMatch');
   const d=tests[0];
   if(d.innerGrid.regular&&d.outerGrid.regular)Plus(C,'bothRegular');
   if(d.innerGrid.count===d.outerGrid.count)Plus(C,'sameRingSize');
   if(d.phaseGap!==null&&d.phaseGap<=angTol)Plus(C,'sameRingPhase');
   if(!d.same)Plus(C,'mixedTrianglesOnly');
   if(d.negative===0)Plus(C,'allOutwardWinding');
  }
  R.push({file:h,stream:q.stream,code:q.code,owner:q.owner,slot:q.slot,at:q.at,face:q.face,displayId:q.displayId,labels,tests});
 }
}
if(W.size)throw Error('missing fixture');
console.log(JSON.stringify({counts:C,rows:R},null,1));
