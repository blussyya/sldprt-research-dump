'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const [R,S,root,scope]=process.argv.slice(2);
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const sha=b=>createHash('sha256').update(b).digest('hex');
const W=JSON.parse(fs.readFileSync(scope)).rows.filter(x=>x.h.startsWith('d0d61cde'));
assert.equal(W.length,1);
const [q]=W;
let src;
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).some(c=>c==='not-a-part'||c==='.git'))continue;
 const b=fs.readFileSync(path.join(root,file));if(sha(b)===q.h){src=b;break;}
}
assert(src);
const A=L.archive(src);assert(A&&A.code===16000&&q.code===16000);
const N0=Buffer.from(P.GUID);
const C={inflate:b=>{const r=z.inflateSync(b,{info:true,maxOutputLength:128<<20});assert.equal(r.engine.bytesWritten,b.length);return r.buffer;},
         inflateRaw:z.inflateRawSync};
const permitted=/^(?:Contents\/)?(?:Header2|CMgr|CMgrHdr2|ModelStamps|Config-[01]-(?:ModelHeader|Partition|FeatureBodies\/LocalBodies))$/i;
const exact=n=>{
 const f=A.names.filter(x=>permitted.test(x)&&x.replace(/^Contents\//i,'') .toLowerCase()===n.toLowerCase());
 assert(f.length<=1);if(!f[0])return null;
 const a=A.read(f[0]);return {name:n,index:A.names.indexOf(f[0]),bytes:a.length,digest:sha(a),data:a};
};
const H=exact('Header2');assert(H);
const Cmgr=exact('CMgr'),Hmgr=exact('CMgrHdr2'),stamps=exact('ModelStamps');
assert(Cmgr&&Hmgr&&stamps);
const meta=JSON.parse(execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{
 input:JSON.stringify({[q.h]:{code:q.code,cmgr:Cmgr.data.toString('base64'),header:Hmgr.data.toString('base64')}}),
 maxBuffer:8<<20
}));
const safe={...A,names:A.names.filter(n=>permitted.test(n))};
const ownChoice=L.select(safe,meta[q.h]);
assert.deepEqual(ownChoice,q.sel);
function parseTrans(b){
 const g=X.parse(b,true);
 assert(!g.error&&g.terminated&&g.consumed===g.total);
 return g;
}
function bodyProof(b,g){
 const N=new Map(g.nodes.map(n=>[n.index,n])),F=g.nodes.filter(n=>n.type===14),BODYs=g.nodes.filter(n=>n.type===12);
 const ss=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 function ptr(n,k){
  assert(n);
  const s=ss.get(n.index+':'+n.name+'.'+k);
  assert(s?.kind==='p'&&s.start>=n.start&&s.end<=n.end);
  const read=x=>g.header.littleEndian?b.readInt16LE(x):b.readInt16BE(x);
  const a=read(s.start);assert(a!==0);
  const v=a>0?a-1:read(s.start+2)*32767-a-1;
  assert(s.end-s.start===(a>0?2:4)&&v===n.values[k]);
  return v;
 }
 function walk(head,type,next,prev,owner){
  const got=[];const all=new Set();let p=head,last=0;
  while(p){
   const n=N.get(p);if(n?.type!==type||all.has(p)||prev&&ptr(n,prev)!==last||!owner(n))return null;
   all.add(p);got.push(n);last=p;p=ptr(n,next);
  }
  return got;
 }
 const tagNames=new Set(['ATOM_ID_2001','BODY_IN_LIGHTWEIGHT_PERM','LAST_BODY_MODIFYING_FEATURE_ID','ENT_TIME_STAMP_2001']);
 const A=new Map(BODYs.map(n=>[n.index,{}]));
 for(const a of g.nodes){
  if(a.type!==81||!A.has(ptr(a,'owner')))continue;
  const d=N.get(ptr(a,'definition')),k=d?N.get(ptr(d,'identifier')):null;
  if(d?.type!==80||k?.type!==79)continue;
  const label=Array.isArray(k.values.string)?k.values.string.join(''):k.values.string;
  if(!tagNames.has(label))continue;
  const ints=a.values.fields.map(x=>N.get(x)).filter(x=>x?.type===82);
  if(ints.length!==1||ints[0].length!==1)continue;
  const it=ints[0],span=ss.get(it.index+':INT_VALUES.values');assert(span?.kind==='d'&&span.end-span.start===4);
  const value=g.header.littleEndian?b.readInt32LE(span.start):b.readInt32BE(span.start);
  assert.equal(it.values.values[0],value);
  const m=A.get(ptr(a,'owner'));(m[label]??=[]).push([value,span.start,span.end]);
 }
 const stores=BODYs.map(B=>{
  const P0=walk(ptr(B,'region'),19,'next','previous',n=>ptr(n,'body')===B.index);
  const known=new Set(),front=new Set();
  let complete=!!P0?.length;
  for(const r of P0??[]){
   const shells=walk(ptr(r,'shell'),13,'next',null,n=>ptr(n,'region')===r.index&&[0,B.index].includes(ptr(n,'body')));
   if(!shells?.length){complete=false;continue;}
   for(const s of shells){
    for(const [head,next,prev,fback,set]of [['face','next','previous','shell',known],['front_face','next_front','previous_front','front_shell',front]]){
      const list=walk(ptr(s,head),14,next,prev,n=>ptr(n,fback)===s.index);
      if(!list){complete=false;continue;}
      list.forEach(n=>set.add(n.index));
    }
   }
  }
  const faceIds=[...new Set([...known,...front])].sort((x,y)=>x-y);
  const types={};for(const i of faceIds){
    const f=N.get(i);const c=N.get(ptr(f,'surface'));if(c){types[c.name]=(types[c.name]??0)+1;}
  }
  return {own:B.index,bodyType:B.values.body_type,ownedComplete:complete,attributes:A.get(B.index),faces:faceIds.length,faceTypes:types};
 });
 const worlds=g.nodes.filter(x=>x.type===101);
 const ordinary=worlds.length===1?walk(ptr(worlds[0],'body'),12,'next','previous',n=>ptr(n,'owner')===worlds[0].index):[];
 return {body:stores,rawFaces:F.length,worldRoots:worlds.map(n=>ptr(n,'body')),worldAllBodies:ordinary?.length===BODYs.length};
}
const rawArchive=[];
const out={h:q.h,saveCode:q.code,selectedMetadata:q.sel.selected,metadataReasons:q.sel.why,active:q.sel.active,
 headerMatches:q.sel.matching,streams:[],partitionChunks:[]};
const manifest=({data,...m})=>m;
for(const id of [0,1]){
 const hdr=exact('Config-'+id+'-ModelHeader'),o=exact('Config-'+id+'-Partition'),l=exact('Config-'+id+'-FeatureBodies/LocalBodies');
 assert(l);
 const match=!!hdr&&hdr.data.equals(H.data);
 assert.equal(match,q.sel.matching.includes(id));
 const r={config:id,headerPresent:!!hdr,local:{...manifest(l),frames:[],rejectedHeaders:[]},ordinary:null,headerEqual:match};
 if(o){
   const sections=P.sections(o.data,0,C);assert(!sections.error&&sections.out[0]?.kind==='partition');
   const f=sections.out[0],b=Buffer.from(f.body),g=parseTrans(b);
   r.ordinary={...manifest(o),expanded:sha(b),bodyData:bodyProof(b,g),types:sections.out.map(x=>x.kind)};
 }
 for(let i=l.data.indexOf(N0);i>=4;i=l.data.indexOf(N0,i+1)){
   const start=i-4,end=i+l.data.readUInt32LE(start);
   if(end>l.bytes||end<=i){r.local.rejectedHeaders.push(start);continue;}
   const u=P.sections(l.data.subarray(0,end),start,C);
   if(u.error||u.out.length!==1||u.out[0].kind!=='plain'){r.local.rejectedHeaders.push(start);continue;}
   const b=Buffer.from(u.out[0].body),g=parseTrans(b);
   const parsed=bodyProof(b,g);
   if(parsed.body.some(v=>v.attributes.ATOM_ID_2001?.some(x=>x[0]===107)))rawArchive.push({config:id,b,g,parsed});
   r.local.frames.push({start,end,expanded:sha(b),expandedBytes:b.length,bodyData:parsed});
 }
 assert(r.local.frames.every((v,i,a)=>i===0||a[i-1].end<=v.start));
 out.streams.push(r);
}
assert(out.streams[0].ordinary===null&&out.streams[1].ordinary);
assert.equal(out.streams.filter(r=>r.headerEqual)[0].config,q.sel.selected);
assert.deepEqual(rawArchive.map(x=>x.config),[0,1]);
const [u,v]=rawArchive;
assert.equal(u.b.length,v.b.length);
const delta=[];
function attribute(i,v){
 const s=v.g.spans.find(x=>x.label==='INT_VALUES.values'&&x.start<=i&&i<x.end);
 if(!s)return null;
 const box=v.g.nodes.find(x=>x.index===s.node);
 const A=v.g.nodes.filter(a=>a.type===81&&a.values.fields.includes(s.node));
 assert.equal(A.length,1);
 const [a]=A,d=v.g.nodes.find(n=>n.index===a.values.definition),k=v.g.nodes.find(n=>n.index===d?.values.identifier);
 const owner=v.g.nodes.find(n=>n.index===a.values.owner);
 assert(d?.type===80&&k?.type===79&&owner&&box?.type===82);
 const tag=Array.isArray(k.values.string)?k.values.string.join(''):k.values.string;
 assert(/^[A-Z0-9_]+$/.test(tag));
 const off=Math.floor((i-s.start)/4),p=s.start+4*off;
 const word=v.g.header.littleEndian?v.b.readInt32LE(p):v.b.readInt32BE(p);
 assert.equal(word,box.values.values[off]);
 return [tag,owner.name,owner.index,off,word];
}
for(let i=0;i<u.b.length;i++)if(u.b[i]!==v.b[i]){
  const span=n=>n.g.spans.filter(s=>s.start<=i&&i<s.end).map(s=>[s.label,s.node??null,s.start,s.end]);
  delta.push({offset:i,previous:span(u),current:span(v),attribute0:attribute(i,u),attribute1:attribute(i,v)});
}
assert.equal(delta.length,87);
const faceOwners=new Set();
const tally={};
for(const d of delta){
 if(!d.attribute0){
    assert(!d.attribute1&&d.previous.length===1&&d.current.length===1);
    const [k]=d.previous[0];
    assert(k==='BODY.highest_node_id'||k==='ATTRIBUTE.node_id');
    tally[k]=(tally[k]??0)+1;
    continue;
 }
 const [tag,kind,id,word,old]=d.attribute0;
 const [tag1,kind1,id1,word1,now]=d.attribute1;
 assert(tag===tag1&&kind===kind1&&id===id1&&word===word1);
 tally[tag]=(tally[tag]??0)+1;
 if(tag==='FACE_ID_2001'){
    assert(kind==='FACE'&&word===1&&old===3&&now===5);
    faceOwners.add(id);
 }else assert(tag==='BODY_IN_LIGHTWEIGHT_PERM'&&kind==='BODY'&&word===0&&old===1&&now===0);
}
assert.deepEqual(tally,{'BODY.highest_node_id':1,'ATTRIBUTE.node_id':1,'FACE_ID_2001':84,'BODY_IN_LIGHTWEIGHT_PERM':1});
assert.equal(faceOwners.size,84);
out.sameAtom107RawDifferences=delta;
out.differenceCounts=tally;
out.firstOrdinaryVsSelectedArchiveAtomOverlap=out.streams[1].ordinary.bodyData.body.flatMap(a=>a.attributes.ATOM_ID_2001??[]).map(x=>x[0])
  .filter(id=>out.streams[1].local.frames.some(f=>f.bodyData.body.some(a=>a.attributes.ATOM_ID_2001?.some(z=>z[0]===id))));
assert.equal(out.firstOrdinaryVsSelectedArchiveAtomOverlap.length,0);
assert.equal(out.streams[1].ordinary.bodyData.rawFaces,92);
console.log(JSON.stringify(out));
