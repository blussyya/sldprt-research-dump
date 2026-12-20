'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateSync,inflateRawSync}=require('node:zlib');
const [R,S,F]=process.argv.slice(2).map(Path=>path.resolve(Path));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const raw=fs.readFileSync(F),sha=x=>createHash('sha256').update(x).digest('hex'),h=sha(raw);
const expect=JSON.parse(fs.readFileSync(S+'/EXP1649/proof.json')).find(q=>q.file.startsWith('580d8676'));
assert(expect&&h===expect.file);assert.equal(path.basename(F,'.sldprt'),h);
const A=L.archive(raw),n=A.exact('Config-0-Partition');assert(n);
const p=P.sections(A.read(n),0,{inflate:inflateSync,inflateRaw:inflateRawSync});assert(!p.error);
const q=p.out.find(s=>s.kind==='partition'),bytes=Buffer.from(q.body),g=X.parse(bytes,true);
assert(!g.error&&g.terminated&&g.consumed===g.total&&!g.header.littleEndian);
assert.equal(sha(bytes),expect.partitionDigest);
const N=new Map(g.nodes.map(node=>[node.index,node]));
const out=[];
function bound(node,key){
 const opts=g.spans.filter(s=>s.node===node.index&&s.label===node.name+'.'+key);assert.equal(opts.length,1);
 const [{start,end,value}]=opts;assert.equal(end-start,8);
 const b=bytes.subarray(start,end),word=b.toString('hex'),x=b.readDoubleBE(0);
 if(value===null)assert.equal(x,-3.14158e13);
 else assert(Object.is(x,value));
 return {node:node.index,at:start,word,value};
}
for(const [rawEdge,rawFace]of [[110,128],[121,192]]){
 const e=N.get(rawEdge),f=N.get(rawFace),b=N.get(e?.values.owner);
 const cap=N.get(83),r=N.get(e?.values.curve),c=N.get(f?.values.surface);
 const p=N.get(e.values.fin),m=N.get(p?.values.other);
 assert(e?.name==='EDGE'&&b?.name==='BODY'&&c?.name==='CYLINDER'&&r?.name==='CIRCLE');
 assert([p,m].every(t=>t?.name==='FIN'&&t.values.edge===e.index)&&m.values.other===p.index);
 assert.deepEqual([p,m].map(t=>N.get(t.values.loop).values.face).sort((a,b)=>a-b),[83,rawFace]);
 const circle=bound(r,'radius'),cylinder=bound(c,'radius');
 const u64=x=>BigInt('0x'+x.word);
 const step=u64(circle)-u64(cylinder);
 const a=u64(cylinder)>>52n&0x7ffn;
 assert(step===16n&&a===1014n&&circle.value-cylinder.value===2**(-57));
 const t={edge:bound(e,'tolerance'),cylinderFace:bound(f,'tolerance'),capFace:bound(cap,'tolerance'),
          bodyLinear:bound(b,'res_linear')};
 out.push({edge:rawEdge,face:rawFace,circle:{node:circle.node,at:circle.at,word:circle.word},
    cylinder:{node:cylinder.node,at:cylinder.at,word:cylinder.word},ulpPowerMetres:Number(a)-1023-52,
    positiveWordSteps:Number(step),t});
}
console.log(JSON.stringify({h,digest:expect.partitionDigest,byteOrder:'be',words:out}));
