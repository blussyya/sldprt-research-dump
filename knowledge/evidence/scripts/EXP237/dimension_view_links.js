'use strict';
const fs=require('node:fs'),p=require('node:path'),Z=require('node:zlib');
const {createHash}=require('node:crypto');
const [root,maps,reader,views]=process.argv.slice(2).map(x=>p.resolve(x));
const {open}=require('../EXP231/plane_owners');
const {streams}=require(p.join(reader,'src/parasolid/partition'));
const indexed=new Map(JSON.parse(Z.gunzipSync(fs.readFileSync(views))).map(q=>[q[0]+':'+q[1],new Set(q[4].map(r=>r[7]))]));
const H=b=>createHash('sha256').update(b).digest('hex');
const counts={}, seen=new Set(), missed=[];
const add=(key,n=1)=>{counts[key]=(counts[key]??0)+n;};
for(const dir of ['test files new','test files original']){
 for(const rel of fs.readdirSync(p.join(root,dir),{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  if(dir==='test files new'&&!/^(SW2011|SW2022)[/\\]/.test(rel))continue;
  const data=fs.readFileSync(p.join(root,dir,rel)),sha=H(data);
  if(seen.has(sha))continue;seen.add(sha);
  const map=JSON.parse(Z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
  const rf=map.streams.find(x=>x.type==='Config-N-ResolvedFeatures'&&/Config-0-ResolvedFeatures$/.test(x.name));
  const cfg=map.streams.find(x=>x.type==='Config-N'&&/Config-0$/.test(x.name));
  if(!rf||!cfg)continue;
  const ids=indexed.get(sha+':'+cfg.id);
  if(!ids)continue;
  let archive;
  try{archive=open(streams(data),rf.name);}
  catch{add('archiveStopped');continue;}
  add('filesCompared');
  for(const o of archive.r.objects.values()){
   if(!Array.isArray(o.views)||!o.class?.startsWith('moDisplay'))continue;
   add('dimensions');
   for(const id of o.views){
    add('referencedIds');
    add('matchedIds',Number(ids.has(id)));
    add('shiftedIdsMatched',Number(ids.has(id+1)));
    if(!ids.has(id))missed.push([sha.slice(0,8),rf.id,o.at,id]);
   }
  }
 }
}
console.log(JSON.stringify({counts,missed},null,2));
