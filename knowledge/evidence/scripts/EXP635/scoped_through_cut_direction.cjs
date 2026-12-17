'use strict';
// EXP-635. Compare the saved through-cut direction with the paired STEP bore.
const fs=require('node:fs'), path=require('node:path'), z=require('node:zlib'), {createHash}=require('node:crypto');
const [root,maps,src,listed,steps]=process.argv.slice(2).map(x=>path.resolve(x));
const {open}=require('../EXP231/plane_owners.js');
const {streams,extractPrimary}=require(path.join(src,'src/parasolid/partition.js'));
const {readBrep}=require(path.join(src,'src/step/read.js'));
const listing=listed&&!listed.endsWith('/-')?new Map(fs.readFileSync(listed,'utf8').trim().split('\n').map(s=>{const k=s.split('\t');return [k[3],k[1].replace(/\.sldprt$/i,'.step')];})):null;
const stat={}, rows=[], seen=new Set();
const inc=(k,n=1)=>{stat[k]=(stat[k]??0)+n;};
const dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0);
const diff=(a,b)=>a.map((x,j)=>x-b[j]);
const originOn=(p,v)=>p.map((x,j)=>x-dot(p,v)*v[j]);
const norm=x=>Math.hypot(...x), tol=1e-9, axisTol=1e-11;
const axisClose=(d,e)=>Math.abs(Math.abs(dot(d,e))-1)<=axisTol;
const dist=(a,b)=>norm(diff(a,b));
function parseProfile(o,r){
 const q=(o?.node?.children??[]).map(k=>k?.ref?r.objects.get(k.ref):k).filter(k=>k?.sketch);
 return q.length===1?q[0].sketch:null;
}
function circles(sk){
 const R=sk?.rot??[[1,0,0],[0,1,0],[0,0,1]], v=sk?.offset??[0,0,0],
       n=R.map(row=>row[2]);
 if(!sk?.points||Math.abs(norm(n)-1)>axisTol)return [];
 const xy=(x,y)=>R.map(row=>dot(row,[x-v[0],y-v[1],-v[2]]));
 return (sk?.arcs?.items??[]).filter(e=>e.s===e.e&&e.a!==0).map(e=>{
  const c=sk.points[e.centre], p=sk.points[e.s];
  return [xy(c.x,c.y),n,Math.hypot(c.x-p.x,c.y-p.y)];
 });
}
function traces(rows){
 const out=[];
 for(const [,v] of rows)if(!out.some(x=>Math.abs(x-v)<=tol))out.push(v);
 return out;
}
function join(M,[c,n,r],side){
 const picked=[];
 for(const f of M.faces){
  const q=f.surface;if(q.type!=='cylinder'||Math.abs(q.r-r)>tol||!axisClose(n,q.a)||dist(originOn(c,n),originOn(q.p,n))>tol)continue;
  const touched=new Set(f.loops.flatMap(l=>l.coedges.map(co=>co.edge)));
  const levels=[];
  for(const g of M.faces){
   if(g.surface.type!=='plane'||!axisClose(n,g.surface.n))continue;
   const shares=g.loops.some(l=>!l.outer&&l.coedges.some(k=>{
    if(!touched.has(k.edge))return false;
    const e=M.edges.get(k.edge)?.curve;
    return e?.type==='circle'&&Math.abs(e.r-r)<=tol&&axisClose(n,e.n);
   }));
   if(!shares)continue;
   const plus=dot(diff(g.surface.p,c),n);
   if(!levels.some(x=>Math.abs(x-plus)<=tol))levels.push(plus);
  }
  if(levels.length!==2)continue;
  const sign=side===1?-1:1;
  const a=levels.map(v=>v*sign).sort((a,b)=>a-b);
  if(Math.abs(a[0])>tol || a[1]<=tol)continue;
  picked.push([f.id,a[1]]);
 }
 return picked;
}
for(const folder of ['test files new','test files original','test files online']){
 const base=path.join(root,folder);
 for(const rel of fs.readdirSync(base,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part'))continue;
  const fn=path.join(base,rel), bytes=fs.readFileSync(fn),d=createHash('sha256').update(bytes).digest('hex');
  if(seen.has(d))continue;seen.add(d);
  const paired=listing?.get(d), step=listing?(paired?path.join(steps,paired):null):fn.replace(/[^/]+$/,'model.step');
  if(!step||!fs.existsSync(step))continue;
  inc('stepPairs');const map=JSON.parse(z.gunzipSync(fs.readFileSync(path.join(maps,d+'.json.gz'))));
  const all=streams(bytes);
  const s=map.streams.find(x=>x.type==='Config-N-ResolvedFeatures'&&/Config-0-ResolvedFeatures$/.test(x.name));
  if(!s)continue;
  let active;
  try{active=extractPrimary(bytes,all).name;}catch(e){inc('noActivePartition');continue;}
  if(active.toLowerCase()!==s.name.replace(/-ResolvedFeatures$/i,'-Partition').toLowerCase()){inc('activeConfigurationIsNotZero');continue;}
  let q;
  try{q=open(all,s.name);}catch(e){inc('archiveIncomplete');continue;}
  const {r,tops,b}=q;
  const features=new Map(tops.filter(o=>o&&typeof o.id==='number').map(o=>[o.id,o]));
  let M;
  try{M=readBrep(fs.readFileSync(step,'utf8'));}catch(e){inc('stepNotSingleSolid');continue;}
  for(const o of tops){
   if(!o||o.class!=='moICE_c'||o.scope?.length!==1||o.scope[0].body?.class!=='moCompSolidBody_c'||o.endSpec?.class!=='moEndSpec_c')continue;
   inc('typedScopeFeature');const face=o.scope[0].body.face;
   const fr0=face?.reps?.[0]?.fr, fr=fr0?.ref?r.objects.get(fr0.ref):fr0;
   const owner=features.get(fr?.feature);
   const sk=parseProfile(o,r);
   const mode=o.endSpec;
   const at=b.readUInt16LE(mode.at)===65535 ? mode.at+6+b.readUInt16LE(mode.at+4) : mode.at+2;
   const direction=b.readUInt32LE(at+10), cond=b.readUInt32LE(at+16);
   if(!owner||owner.at>=o.at||direction>1||cond!==1||mode.dim||mode.dim2)continue;
   inc('earlierTypedScopeSource');
   const c=circles(sk);
   if(!c.length)continue;
   inc('typedScopeWithCircleSketch');
   let passed=0, wrongDirection=0, wrongRad=0, wrongCenter=0, nt=0;
   for(const shape of c){
    if(!(shape[2]>tol))continue;nt++;
    const spans=traces(join(M,shape,1-direction));
    passed+=spans.length===1;
    wrongDirection+=join(M,shape,direction).length>0;
    wrongRad+=join(M,[shape[0],shape[1],shape[2]*1.001],1-direction).length>0;
    const axis=shape[1], j=axis.findIndex(x=>Math.abs(x)<.6), t=[0,0,0];
    t[j]=1;
    const shift=originOn(t,axis), center=shape[0].map((x,i)=>x+shift[i]*100*tol/norm(shift));
    wrongCenter+=join(M,[center,axis,shape[2]],1-direction).length>0;
   }
   inc('joinedProfiles',Number(nt>0&&passed===nt));inc('testedCircles',nt);inc('matchedCircles',passed);
   inc('sameAsBlindBossDirectionMatches',wrongDirection);inc('perturbedRadiusMatches',wrongRad);
   inc('shiftedCenterMatches',wrongCenter);inc('direction'+direction,nt);
   rows.push([d.slice(0,8),s.id,map.version,o.at,owner.at,o.scope[0].body.at,at,at+10,direction,nt,passed,wrongDirection,wrongRad,wrongCenter]);
  }
 }
}
console.log(JSON.stringify({stat,rows:rows.sort()},null,2));
