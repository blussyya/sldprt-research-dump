'use strict';

// Match all precomputed corner sets against the saved display; do not open native bodies.
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,prediction]=process.argv.slice(2).map(p=>path.resolve(p));
const P=fs.readFileSync(prediction),W=JSON.parse(P);
const display=require(reader+'/src/display');
const sha=x=>createHash('sha256').update(x).digest('hex');
const pack=new DataView(new ArrayBuffer(4));
const bits=x=>{pack.setFloat32(0,Number(x),true);return pack.getUint32(0,true);};
const noZero=x=>x===0x80000000?0:x;
const bKey=v=>v.map(x=>noZero(bits(x))).join(':');
const key=v=>[...new Set(v.map(bKey))].sort().join('|');
const ordered=v=>v.flat().map(bits);
const encode=v=>{const b=Buffer.alloc(4*v.length);v.forEach((x,i)=>b.writeUInt32LE(x,4*i));return b;};
const candidates={};
for(const k of ['source','opposite','shifted']){
 const m=new Map();
 for(const r of W.positions){
  const V=r.predictions[k],s=key(V);
  if(m.has(s)||new Set(V.map(bKey)).size!==4)throw Error('ambiguous source quad');
  m.set(s,{P:r.p,sketchAt:r.sketchAt,sideAt:r.sideAt,bits:ordered(V)});
 }
 candidates[k]=m;
}
let part;
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(path.join(root,rel));
 if(sha(b)===W.file){part=b;break;}
}
if(!part)throw Error('fixture missing');
const D=display.parseSLDPRT(part,z.inflateRawSync,z.inflateSync);
const results=Object.fromEntries(Object.keys(candidates).map(k=>[k,[]]));
let eligible=0;
for(const f of D.faces){
 if(f.triangleIndices.length!==6)continue;
 const V=[...f.triangleIndices].map(i=>Array.from(f.vertices.slice(3*i,3*i+3)));
 if(new Set(V.map(bKey)).size!==4)continue;
 eligible++;
 const s=key(V);
 for(const [k,m]of Object.entries(candidates)){
  const pred=m.get(s);
  if(!pred)continue;
  const good=encode(pred.bits),actual=encode(ordered(V));
  results[k].push({P:pred.P,sketchAt:pred.sketchAt,sideAt:pred.sideAt,rawId:f.metadata?.rawId??null,
                   bytes:actual.length,expectedSHA256:sha(good),savedSHA256:sha(actual),exact:good.equals(actual)});
 }
}
if(results.source.length!==4||results.source.some(r=>!r.exact)||new Set(results.source.map(r=>r.P)).size!==4
  ||results.opposite.length||results.shifted.length)throw Error('display check failed');
console.log(JSON.stringify({file:W.file,stream:W.stream,owner:W.owner,predictionSHA256:sha(P),
 display:{...D.stats,errors:D.errors,eligible},results},null,1));
