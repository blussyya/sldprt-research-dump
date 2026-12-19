'use strict';

const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,scope,...roots]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),D=require(reader+'/src/display');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},seen=new Set(),rows=[];
const wanted=new Set(JSON.parse(fs.readFileSync(scope,'utf8')).reports.filter(r=>r.savedTriangles===0).map(r=>r.file));
for(const root of roots)for(const f of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
  const at=path.join(root,f),raw=fs.readFileSync(at),h=createHash('sha256').update(raw).digest('hex');
  if(!wanted.has(h)||seen.has(h))continue;
  seen.add(h);
  const all=P.streams(raw,codec);
  const displayStreams=Object.entries(all).filter(([k])=>/DisplayLists/i.test(k)).map(([,v])=>v.length);
  const d=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate);
  const part=path.parse(at).name.toLowerCase();
  const stl=fs.readdirSync(path.dirname(at)).some(n=>n.toLowerCase()===part+'.stl');
  rows.push({file:h,displayStreams,stlSibling:stl,faces:d.faces.length,errorCount:d.errors.length,
             unsupportedFaceRecords:d.stats?.rejected??null});
}
console.log(JSON.stringify({rows},null,1));
