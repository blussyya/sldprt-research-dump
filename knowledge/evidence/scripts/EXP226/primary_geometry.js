'use strict';
const fs=require('node:fs'), p=require('node:path'), Z=require('node:zlib');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const {streams}=require(p.join(reader,'src/parasolid/partition.js'));
const {parse}=require(p.join(reader,'src/parasolid/xt.js'));
const H=b=>createHash('sha256').update(b).digest('hex');
const out=[], seen=new Set();
for (const dir of ['test files new','test files online','test files original']){
 for (const name of fs.readdirSync(p.join(root,dir),{recursive:true}).sort()){
  if (!/\.sldprt$/i.test(name)||name.split(p.sep).includes('not-a-part')) continue;
  const bytes=fs.readFileSync(p.join(root,dir,name));
  const sha=H(bytes);if(seen.has(sha)) continue;seen.add(sha);
  const map=JSON.parse(Z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
  const sm=streams(bytes);
  for (const s of map.streams){
   if (s.type!=='Config-N-Partition') continue;
   const key=s.name.split('-')[1], b=Buffer.from(sm[s.name]);
   const acc=new Map(), plan=[];
   for (const pack of s.parts){
    if (pack.kind!=='partition'||pack.mode!=='frame') continue;
    const raw=Buffer.concat(pack.chunks.map(([a,z])=>Z.inflateSync(b.subarray(a+8,z))));
    assert.equal(H(raw),pack.digest);
    const tree=parse(raw,true);
    if (tree.error) continue;
    const N=new Map(tree.nodes.map(n=>[n.index,n]));
    const face=tree.nodes.filter(n=>n.type===14);
    if(!face.length)continue;
    for (const n of face){
      const flat=N.get(n.values.surface);
      if (flat?.type===50) plan.push([flat.values.pvec,flat.values.normal]);
    }
    for(const n of tree.nodes){
      if(n.type!==18)continue;
      const v=N.get(n.values.point);
      if(v?.type!==29)continue;
      acc.set(v.values.pvec.join(','),v.values.pvec);
    }
   }
   if(acc.size||plan.length)out.push([sha,key,[...acc.values()],plan]);
  }
 }
}
process.stdout.write(JSON.stringify(out));
