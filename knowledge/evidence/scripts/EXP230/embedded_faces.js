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
   if(s.type!=='Config-N-ResolvedFeatures')continue;
   const b=Buffer.from(sm[s.name]);
   for(const pack of s.parts){
    if(pack.kind!=='plain'||pack.mode!=='frame')continue;
    const raw=Buffer.concat(pack.chunks.map(([a,z])=>Z.inflateSync(b.subarray(a+8,z))));
    assert.equal(H(raw),pack.digest);
    const t=parse(raw,true);
    if(t.error){out.push([sha,s.id,pack.start,pack.end,null]);continue;}
    const N=new Map(t.nodes.map(n=>[n.index,n]));
    const types=t.nodes.filter(n=>n.type===14);
    if(types.length!==1){out.push([sha,s.id,pack.start,pack.end,{faces:types.length}]);continue;}
    const n=types[0], flat=N.get(n.values.surface);
    if(flat?.type!==50){out.push([sha,s.id,pack.start,pack.end,{surface:flat?.type}]);continue;}
    const pts=t.nodes.filter(n=>n.type===29).map(n=>n.values.pvec);
    const lines=t.nodes.filter(n=>n.type===30).length;
    const rings=[], unsupported=[];
    for(const e of t.nodes.filter(n=>n.type===16)){
      const curve=N.get(e.values.curve);
      if(curve?.type===30)continue;
      const f=N.get(e.values.fin), other=N.get(f?.values.other);
      if(curve?.type===31&&f&&other&&!f.values.vertex&&!other.values.vertex){
       const r=curve.values;
       rings.push([r.centre,r.normal,r.x_axis,r.radius]);
      } else unsupported.push(curve?.type??null);
    }
    out.push([sha,s.id,pack.start,pack.end,{n:flat.values.normal,o:flat.values.pvec,pts,rings,unsupported,lines}]);
   }
  }
 }
}
process.stdout.write(JSON.stringify(out));
