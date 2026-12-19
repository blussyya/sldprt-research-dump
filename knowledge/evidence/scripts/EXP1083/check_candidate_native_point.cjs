'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,root,maps]=process.argv.slice(2).map(y=>p.resolve(y));
const P=require(reader+'/src/parasolid/partition'),X=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),G=require(reader+'/src/geom/eval');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},rows=[];
for(const n of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(n))continue;
 const b=fs.readFileSync(p.join(root,n)),h=createHash('sha256').update(b).digest('hex');
 if(!h.startsWith('3edbf014'))continue;
 const A=P.streams(b,codec),mi=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
 const s=mi.streams.find(s=>s.id===9),cfg=s.name,key=cfg.replace('ResolvedFeatures','Partition'),B=Buffer.from(A[cfg]);
 const xyz=[0,8,16].map(i=>B.readDoubleLE(50397+i));
 if(xyz[1]!==.0001||xyz[2]!==.02)throw Error('expected candidate');
 const blocks=P.sections(A[key],0,codec).out;
 function check(x,state){
  let m;try{m=build(x);}catch(e){return;}
  const d=[...m.vertices.values()].filter(v=>v.p).map(v=>G.dist(v.p,xyz));
  const f=m.faces.filter(s=>s.surface.type==='plane').map(f=>[f.id,Math.abs(G.surfaceDistance(f.surface,xyz).d)]);
  const near=[...m.vertices.values()].filter(v=>v.p&&Math.abs(v.p[2]-xyz[2])<=1e-9);
  rows.push([state,Math.min(Infinity,...d),d.filter(q=>q<=1e-9).length,f.filter(r=>r[1]<=1e-9).map(r=>r[0]),near.length]);
 }
 for(const [j,s]of blocks.entries()){
  if(s.kind!=='partition')continue;
  const raw=Buffer.from(s.body),X0=X.parse(raw,true);
  if(X0.error)continue;
  check(X0,[j,null]);
  if(blocks[j+1]?.kind==='deltas')delta(Buffer.from(blocks[j+1].body),{bytes:raw,parsed:X0},X,(g,L)=>check({...X0,nodes:[...L.values()]},[j,g.id]));
 }
}
console.log(JSON.stringify(rows,null,1));
