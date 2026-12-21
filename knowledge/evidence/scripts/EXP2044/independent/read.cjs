'use strict';
const fs=require('node:fs'),p=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,ROOT]=process.argv.slice(2).map(x=>p.resolve(x));
const O=require(R+'/src/container/ole'),P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const sha=b=>createHash('sha256').update(b).digest('hex');
const roster=fs.readFileSync(S+'/EXP1894/final.json');
assert.equal(sha(roster),'44bd6aeb87e9f8159aa5b7a2a418519a0834d0d6260b38c104c5b6ef3906df98');
const W=new Map(JSON.parse(roster).filter(q=>q.group==='net'&&q.code===3400).map(q=>[q.h,q]));
assert.equal(W.size,10);
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||p.dirname(f).split(p.sep).includes('not-a-part'))continue;
 const part=fs.readFileSync(p.join(ROOT,f)),h=sha(part),q=W.get(h);
 if(!q)continue;W.delete(h);
 const i=q.selection.selected,tag='Config-'+i,arc=O.read(part),entries=arc.entries.filter(e=>e.type===2);
 const read=names=>{
   const es=entries.filter(e=>names.some(n=>e.name===n||e.name==='Contents/'+n));assert(es.length<=1);
   return es.length?Buffer.from(arc.stream(es[0])):null;
 };
 const cfg=read([tag]),header=read(['Header2']),pn=q.frames[0].source;
 assert(new RegExp('^(?:Contents/)?'+tag+'-Partition$').test(pn));
 const nb=read([tag+'-Partition']);
 assert(nb&&sha(nb)===q.frames[0].streamDigest);
 const a=P.sections(nb,0),b=Buffer.from(a.out[0].body);
 assert(!a.error&&a.out[0].kind==='partition'&&sha(b)===q.frames[0].expandedDigest);
 const g=X.parse(b,true);assert(!g.error&&g.terminated&&g.total===g.consumed&&g.header.schema===q.frames[0].schema);
 const N=new Map(g.nodes.map(x=>[x.index,x]));
 const reg=body=>{
  const out=new Set();let k=body.values.region,prev=0;
  while(k){const t=N.get(k);if(t?.type!==19||t.values.previous!==prev||t.values.body!==body.index||out.has(k))return null;
   out.add(k);prev=k;k=t.values.next;}
  return out;
 };
 const roots=new Map(g.nodes.filter(x=>x.type===12).map(x=>[x.index,reg(x)]));
 function owner(face){
    const out=new Set();
    for(const [k,head,next,prev]of [['shell','face','next','previous'],['front_shell','front_face','next_front','previous_front']]){
      const sh=N.get(face.values[k]),rr=N.get(sh?.values.region),body=N.get(rr?.values.body);
      if(sh?.type!==13||rr?.type!==19||body?.type!==12||!roots.get(body.index)?.has(rr.index)||sh.values.body&&sh.values.body!==body.index)return null;
      let j=rr.values.shell;const ss=new Set(),fs=new Set();
      while(j){const s=N.get(j);if(s?.type!==13||s.values.region!==rr.index||ss.has(j))return null;ss.add(j);j=s.values.next;}
      if(!ss.has(sh.index))return null;
      let ix=sh.values[head],last=0;
      while(ix){const f=N.get(ix);if(f?.type!==14||f.values[k]!==sh.index||f.values[prev]!==last||fs.has(ix))return null;fs.add(ix);last=ix;ix=f.values[next];}
      if(!fs.has(face.index))return null;
      out.add(body.index);
    }
    return out.size===1?[...out][0]:null;
 }
 const nam=[];
 for(const n of g.nodes){
   if(n.type!==81)continue;
   const d=N.get(n.values.definition),id=N.get(d?.values.identifier),f=N.get(n.values.owner);
   const name=Array.isArray(id?.values.string)?id.values.string.join(''):id?.values.string;
   if(d?.type!==80||id?.type!==79||f?.type!==14||name!=='FACE_ID_2001')continue;
   const w=N.get(n.values.fields?.[2]);
   if(w?.type!==82||!Array.isArray(w.values.values))continue;
   const span=g.spans.find(x=>x.node===w.index&&x.label==='INT_VALUES.values');
   assert(span?.kind==='d'&&span.start>=w.start&&span.end<=w.end&&span.end-span.start===4*w.length);
   assert(Array.isArray(n.values.fields)&&n.values.fields.length===4&&n.values.fields[0]===0&&n.values.fields[1]===0);
   const get=a=>g.header.littleEndian?b.readInt32LE(a):b.readInt32BE(a);
   assert(w.values.values.length===w.length&&w.values.values.every((x,j)=>get(span.start+4*j)===x));
   nam.push([f.index,f.values.node_id??null,owner(f),n.index,span.start,w.values.values]);
 }
 console.log(JSON.stringify({h,i,c:3400,ns:q.frames[0].expandedDigest,sd:q.frames[0].streamDigest,head:header?.toString('base64')??null,
   config:cfg?.toString('base64')??null,faces:nam,faceCount:q.frames[0].faceCount}));
}
assert.equal(W.size,0);
