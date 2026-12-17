'use strict';
const fs=require('node:fs'), p=require('node:path'), Z=require('node:zlib');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [root,maps,source]=process.argv.slice(2).map(x=>p.resolve(x));
const {open}=require('../EXP231/plane_owners.js');
const {streams}=require(p.join(source,'src/parasolid/partition.js'));
const {readBrep}=require(p.join(source,'src/step/read.js'));
const H=b=>createHash('sha256').update(b).digest('hex');
const one=new Set(['C00','C01','C02','C03','C04','C05','C06','C07','C08','C09','C10','C11','C12','C23','C24']);
const bore=new Set(['C04','C05','C06','C07','C08','C11']);
const metres=1e-9;
const rows=[], stats={}, checked=new Set();
const inc=(field,n=1)=>{stats[field]=(stats[field]??0)+n;};
const dot=(a,b)=>a.reduce((x,y,i)=>x+y*b[i],0);

function axialLength(M,o,r){
 const profiles=(o.node.children??[]).map(k=>k?.ref?r.objects.get(k.ref):k).filter(k=>k?.sketch);
 assert.equal(profiles.length,1);
 const matrix=profiles[0].sketch.rot;
 const n=matrix?matrix.map(row=>row[2]):[0,0,1];
 const vals=[];
 for(const v of M.vertices.values())vals.push(dot(v.p,n));
 for(const e of M.edges.values()){
  const c=e.curve;
  if(c.type==='circle'&&Math.abs(Math.abs(dot(c.n,n))-1)<=1e-12)vals.push(dot(c.c,n));
 }
 assert(vals.length);
 return Math.max(...vals)-Math.min(...vals);
}

function throughBores(M){
 const out=[];
 for(const f of M.faces){
  const cyl=f.surface;
  if(cyl.type!=='cylinder')continue;
  const ids=new Set(f.loops.flatMap(l=>l.coedges.map(c=>c.edge)));
  const axial=[];
  for(const other of M.faces){
   const v=other.surface;
   if(v.type!=='plane'||Math.abs(Math.abs(dot(v.n,cyl.a))-1)>1e-12)continue;
   const sharesRing=other.loops.some(l=>!l.outer&&l.coedges.some(co=>{
    if(!ids.has(co.edge))return false;
    const c=M.edges.get(co.edge).curve;
    return c.type==='circle'&&Math.abs(c.r-cyl.r)<=metres
     &&Math.abs(Math.abs(dot(c.n,cyl.a))-1)<=1e-12;
   }));
   if(sharesRing)axial.push(dot(v.p,cyl.a));
  }
  const dist=axial.length&&Math.max(...axial)-Math.min(...axial);
  if(dist<=metres)continue;
  const ax=cyl.a.find(x=>Math.abs(x)>1e-12)<0?cyl.a.map(x=>-x):cyl.a;
  const a0=dot(cyl.p,ax), c=cyl.p.map((x,i)=>x-a0*ax[i]);
  const poles=axial.map(x=>dot(ax,cyl.a)*x).sort((a,b)=>a-b);
  const key=[...ax,...c,cyl.r,poles[0],poles.at(-1)];
  if(!out.some(k=>k.every((x,i)=>Math.abs(x-key[i])<=metres)))out.push(key);
 }
 return out;
}

function header(b,pos){
 const mark=b.readUInt16LE(pos);
 if(mark===0xffff){
  assert.equal(b.readUInt16LE(pos+2),1);
  const size=b.readUInt16LE(pos+4);
  assert.equal(b.subarray(pos+6,pos+6+size).toString('ascii'),'moEndSpec_c');
  return pos+6+size;
 }
 assert(mark>=0x8000&&mark<0xffff);
 return pos+2;
}

for(const dir of ['test files new','test files original']){
 for(const rel of fs.readdirSync(p.join(root,dir),{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  if(dir==='test files new'&&!/^(SW2011|SW2022)[/\\]/.test(rel))continue;
  const filename=p.join(root,dir,rel), data=fs.readFileSync(filename), sha=H(data);
  if(checked.has(sha))continue;checked.add(sha);
  const map=JSON.parse(Z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
  const s=map.streams.find(x=>x.type==='Config-N-ResolvedFeatures'&&/Config-0-ResolvedFeatures$/.test(x.name));
  if(!s){inc('noConfig0ResolvedFeatures');continue;}
  let selected;
  try{selected=open(streams(data),s.name);}
  catch{inc('archiveStopped');continue;}
  assert(['','0000'].includes(selected.tail));
  const {r,b,tops}=selected;
  const cases=tops.filter(o=>o?.endSpec?.class==='moEndSpec_c');
  if(!cases.length)continue;
  inc('archivesWithSpecs');
  const id=rel.match(/(?:^|[/\\])(C\d\d)_/)?.[1];
  const file=filename.replace(/[^/\\]+$/,'model.step');
  const model=id&&(one.has(id)||id==='C20')&&fs.existsSync(file)?readBrep(fs.readFileSync(file,'utf8')):null;
  if(model&&bore.has(id)){
   const expected=cases.filter(x=>!x.endSpec.dim&&!x.endSpec.dim2).flatMap(o=>{
    const children=(o.node.children??[]).map(k=>k?.ref?r.objects.get(k.ref):k).filter(k=>k?.sketch);
    assert.equal(children.length,1);
    const sk=children[0].sketch;
    return sk.arcs.items.filter(e=>e.s===e.e&&e.a!==0).map(e=>{
     const v=sk.points[e.s],c=sk.points[e.centre];
     return Math.hypot(v.x-c.x,v.y-c.y);
    });
   });
   const spans=throughBores(model);
   assert.equal(spans.length,expected.length,sha.slice(0,8)+' through bore count');
   const radii=spans.map(x=>x[6]).sort((a,b)=>a-b);
   assert(expected.sort((a,b)=>a-b).every((x,i)=>Math.abs(x-radii[i])<=metres),sha.slice(0,8)+' through bore radii');
   inc('stepOpenCylindricalCuts',spans.length);
  }
  for(const o of cases){
   const e=o.endSpec, start=header(b,e.at), dim=[e.dim,e.dim2];
   assert.equal(e.x0,b.subarray(start,start+24).toString('hex'));
   const params=dim.map(q=>q?.handle?.dim?.param??null);
   assert(params.every((x,i)=>x||!dim[i]));
   const ds=params.map(q=>q?.value??null);
   const first=b.readUInt32LE(start+16), flag=b[start+2], earlier=b.readUInt32LE(start+10);
   if(ds[0]!==null||ds[1]!==null)assert.equal(first,0);
   else assert.equal(first,1);
   assert.equal(flag,ds[1]===null?1:0);
   inc('condition.'+first);
   inc('depthCount.'+ds.filter(x=>x!==null).length);
   inc('earlierWord.'+earlier);
   inc('earlierWord'+earlier+'Condition'+first);
   let span=null;
   if(model&&ds[0]!==null&&(id==='C20'||o.class==='moExtrusion_c'&&one.has(id))){
    span=axialLength(model,o,r);
    assert(Math.abs(span-ds.reduce((a,v)=>a+(v??0),0))<=metres,sha.slice(0,8)+' axial length');
    inc('stepDepthSumChecks');
    if(ds[1]!==null&&Math.abs(span-ds[0])>metres)inc('stepFirstDepthAloneFails');
   }
   const scalarSpans=params.flatMap(q=>q?[[q.end-8,q.end]]:[]);
   rows.push([sha,s.id,map.version,o.id,e.at,start,e.end,
              first,earlier,flag,scalarSpans,span,ds,r.legacy]);
  }
 }
}
process.stdout.write(JSON.stringify({counts:stats,rows},null,2)+'\n');
