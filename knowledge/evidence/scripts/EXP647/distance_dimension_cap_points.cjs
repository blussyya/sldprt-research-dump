'use strict';
// EXP-647. Check two saved dimension placement points against paired STEP caps.
const fs=require('node:fs'),p=require('node:path'),Z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,source]=process.argv.slice(2).map(x=>p.resolve(x));
const {open}=require('../EXP231/plane_owners.js');
const {streams,extractPrimary}=require(p.join(source,'src/parasolid/partition.js'));
const {readBrep}=require(p.join(source,'src/step/read.js'));
const stats={},rows=[],seen=new Set();
const add=(name,n=1)=>{stats[name]=(stats[name]??0)+n;};
const EPS=1e-9, ANG=1e-11;
const dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0);
const norm=a=>Math.hypot(...a), diff=(a,b)=>a.map((x,i)=>x-b[i]);
for(const folder of ['test files new','test files original','test files online']){
 const base=p.join(root,folder);
 for(const rel of fs.readdirSync(base,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const file=p.join(base,rel), step=file.replace(/[^/]+$/,'model.step');
  if(!fs.existsSync(step))continue;
  const bytes=fs.readFileSync(file),d=createHash('sha256').update(bytes).digest('hex');
  if(seen.has(d))continue;seen.add(d);
  const map=JSON.parse(Z.gunzipSync(fs.readFileSync(p.join(maps,d+'.json.gz'))));
  const all=streams(bytes);let q,M,active;
  try{active=extractPrimary(bytes,all).name;M=readBrep(fs.readFileSync(step,'utf8'));}
  catch{continue;}
  const rf=active.replace(/-Partition$/i,'-ResolvedFeatures');
  const s=map.streams.find(v=>v.name===rf);
  if(!s)continue;
  try{q=open(all,rf);}catch{continue;}
  const {b,tops,r}=q;
  const boss=tops.filter(o=>o?.endSpec?.class==='moEndSpec_c');
  if(boss.length!==1||boss[0].class!=='moExtrusion_c')continue;
  const o=boss[0], end=o.endSpec, dm=end.dim;
  const val=dm?.handle?.dim?.param?.value??null;
  if(!(val>EPS)||end.dim2||!dm?.x1len||!dm.fav?.at)continue;
  const ss=(o.node.children??[]).map(k=>k?.ref?r.objects.get(k.ref):k).filter(v=>v?.sketch);
  if(ss.length!==1)continue;
  const sk=ss[0].sketch,R=sk.rot??[[1,0,0],[0,1,0],[0,0,1]],n=R.map(v=>v[2]),t=sk.offset??[0,0,0];
  if(Math.abs(norm(n)-1)>ANG)continue;
  const origin=R.map(a=>-dot(a,t));
  const caps=M.faces.filter(f=>f.surface.type==='plane'&&Math.abs(Math.abs(dot(f.surface.n,n))-1)<ANG)
              .map(f=>dot(diff(f.surface.p,origin),n)).sort((a,b)=>a-b);
  const levels=caps.filter((x,i)=>i===0||x-caps[i-1]>EPS);
  if(levels.length!==2||Math.abs(levels[1]-levels[0]-val)>EPS)continue;
  add('independentCapDistance');
  const start=dm.fav.at-dm.x1len, chunk=b.subarray(start,dm.fav.at);
  const candidates=map.version===4700?[21,45]:map.version===15000?[23,47]:null;
  if(!candidates){add('noMeasuredReleaseForm');continue;}
  const test=shift=>{
   const xy=candidates.map(a=>[0,8,16].map(j=>chunk.readDoubleLE(a+j+shift)));
   const qu=xy.map(x=>dot(diff(x,origin),n));
   const diff0=diff(xy[1],xy[0]), axial=dot(diff0,n);
   const off=norm(diff0.map((x,j)=>x-axial*n[j]));
   const up=Math.abs(qu[0]-levels[0])<=EPS&&Math.abs(qu[1]-levels[1])<=EPS;
   const down=Math.abs(qu[0]-levels[1])<=EPS&&Math.abs(qu[1]-levels[0])<=EPS;
   return [up,down,off,Math.abs(Math.abs(axial)-val),xy];
  };
  const [up,down,off,err,xy]=test(0);
  add('pointPairsCompared');
  add('capPlanesAgree',Number(up||down));
  add('fromLowToHigh',Number(up));add('fromHighToLow',Number(down));
  add('axialDisplacementAgrees',Number(off<=EPS&&err<=EPS));
  add('nonOriginPlanarPoint',Number(xy.some(a=>norm(diff(a,origin).map((x,j)=>x-dot(diff(a,origin),n)*n[j]))>EPS)));
  add('placementStartsAfterParameter',Number(start===dm.handle.dim.param.end));
  const pass=sh=>{const [u,v,lat,e]=test(sh);return (u||v)&&lat<=EPS&&e<=EPS;};
  add('shift2Matches',Number(pass(2)));add('shiftMinus2Matches',Number(pass(-2)));
  rows.push([d.slice(0,8),s.id,map.version,start,chunk.length,candidates,up,down,off,err,start===dm.handle.dim.param.end]);
 }
}
console.log(JSON.stringify({stats,rows:rows.sort()},null,2));
