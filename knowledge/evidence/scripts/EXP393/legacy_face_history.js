'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),crypto=require('node:crypto');
const [root,reader,ranges,out]=process.argv.slice(2).map(s=>path.resolve(s));
const P=require(path.join(reader,'src/parasolid/partition')),X=require(path.join(reader,'src/parasolid/xt'));
const S=require('../EXP169/stages.js');
process.env.DETAIL='1';
const wanted=new Map();
for(const [d,i,j,c,p,a,k,id,native,complete] of JSON.parse(zlib.gunzipSync(fs.readFileSync(ranges)))) {
 if(c!==6000||native===null||id===native)continue;
 if(!wanted.has(d))wanted.set(d,[]);
 wanted.get(d).push([i,j,a,id,native,complete]);
}
const R=[];
for(const dir of ['test files new','test files original','test files online']){
 for(const rel of fs.readdirSync(path.join(root,dir),{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,dir,rel)),d=crypto.createHash('sha256').update(raw).digest('hex');
  if(!wanted.has(d))continue;
  const refs=wanted.get(d);wanted.delete(d);
  const all=P.streams(raw),{configuration,parsed}=P.readBody(raw);
  const {out:parts,error}=P.sections(all[configuration.name],0);
  if(error||parts.length!==2||parts[1].kind!=='deltas')throw Error('Unexpected partition chain');
  const base=Buffer.from(parts[0].body),hist=Buffer.from(parts[1].body);
  const h=S.delta(hist,{bytes:base,parsed:X.parse(base,true)},X);
  if(h.error)throw Error(h.error);
  const ids=new Set(parsed.nodes.filter(n=>n.type===14).map(n=>n.values.section_node_id??n.values.node_id));
  const rows=[];
  for(const [p,q,t,n,m,fields] of h.spans){
   if(t!==14)continue;
   const f=fields.find(([x,y,name])=>name==='node_id');
   if(!f)throw Error('Missing FACE id');
   const [x,y,name,ty]=f, reader=new X.Reader(hist,true);reader.p=x;
   const id=reader.value(ty);
   if(reader.p!==y)throw Error('Partial FACE id');
   rows.push([p,n,id]);
  }
  const absent=refs.filter(r=>!ids.has(r[3]));
  const exact=refs.filter(r=>r[5]);
  const matching=refs.map(row=>[...row,ids.has(row[3]),rows.filter(item=>item[2]===row[3])]);
  R.push([d,h.stages.length,rows.length,refs.length,absent.length,exact.length,matching]);
 }
}
if(wanted.size)throw Error('Missing fixtures');
R.sort((a,b)=>a[0].localeCompare(b[0]));
fs.writeFileSync(out,JSON.stringify(R,null,2)+'\n');
const counts=R.map(([d,stages,faceRecords,candidates,absent,complete,matching])=>({
  sha256:d, stages, faceRecords, candidates, absent, complete,
  candidateIdsInHistory:matching.filter(r=>r.at(-1).length).length,
}));
console.log(JSON.stringify({files:counts},null,2));
