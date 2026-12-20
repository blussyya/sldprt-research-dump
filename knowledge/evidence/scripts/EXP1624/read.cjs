'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{createHash}=require('node:crypto');
const [R,S,ROOT,W]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const {topology}=require(R+'/src/parasolid/topology'),z=require('node:zlib');
const want=new Map(),results=[];
const rows=JSON.parse(fs.readFileSync(W)).rows.filter(r=>r[2]===16000);
for(const row of rows)want.set(row[0],[...(want.get(row[0])??[]),row]);
const hash=b=>createHash('sha256').update(b).digest('hex');
const signature=Buffer.from('7dc39425ad49b2547dc39425ad49b254','hex');
const txt=v=>Array.isArray(v)?v.join(''):v;
for(const name of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(ROOT,name)),h=hash(raw),id=h.slice(0,8),pending=want.get(id);
 if(!pending)continue;want.delete(id);
 const A=L.archive(raw),es=A.ole?O.read(raw).entries.filter(e=>e.type===2):Z.readDirectory(raw);
 const [idx]=new Set(pending.map(r=>r[1])),e=es[idx];
 assert(/^((?:Contents\/)?Config-\d+)-ResolvedFeatures$/.test(e.name));
 const pref=e.name.match(/^((?:Contents\/)?Config-\d+)-ResolvedFeatures$/)[1],
       rf=A.ole?Buffer.from(O.read(raw).stream(e)):z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:e.size}),
       local=A.read(A.exact(pref.replace(/^Contents\//,'')+'-FeatureBodies/LocalBodies'));
 assert(A.code===16000&&local);
 if(!A.ole)assert(rf.length===e.size&&Z.crc32(rf)===e.crc);
 for(const [,stream,code,source,a,_,N,owner,_pos,x,y,related]of pending){
  assert(stream===idx&&code===16000);
  const end=source+4+local.readUInt32LE(source),chain=P.sections(local.subarray(0,end),source,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
  assert(!chain.error&&chain.out.length===1&&['partition','plain'].includes(chain.out[0].kind));
  const G=X.parse(chain.out[0].body,true);assert(!G.error&&G.terminated&&G.consumed===G.total&&!topology(G).errors.length);
  const map=new Map(G.nodes.map(n=>[n.index,n])),names=new Map();
  for(const attr of G.nodes.filter(n=>n.name==='ATTRIBUTE')){
    const def=map.get(attr.values.definition), label=txt(map.get(def?.values.identifier)?.values.string),t=map.get(attr.values.owner);
    if(!['EDGE_ID_2001','FACE_ID_2001'].includes(label)||!['FACE','EDGE'].includes(t?.name))continue;
    const v=map.get(attr.values.fields[2])?.values.values;
    if(!Array.isArray(v))continue;
    const j=names.get(t.index)??[];j.push(v);names.set(t.index,j);
  }
  for(const [begin,guid,ptr,release,expected,[countAt,q,count,v]]of related){
    const f=map.get(ptr);assert.equal(f.name,'FACE');
    assert(rf.subarray(q-16,q).equals(signature)&&rf.readUInt32LE(countAt)===count&&rf.readUInt16LE(q)===0);
    assert.equal(rf.readUInt32LE(guid-14),release);
    assert.deepEqual(Array.from({length:count-1},(_,j)=>rf.readUInt16LE(q+2+2*j)),v);
    const loops=[];
    for(let loop=f.values.loop;loop;loop=map.get(loop).values.next){
      const first=map.get(loop).values.fin,rows=[];let j=first;
      do{
       const t=map.get(j),e=map.get(t.values.edge),other=map.get(t.values.other),vertex=map.get(t.values.vertex),peer=map.get(map.get(other?.values.loop)?.values.face);
       assert(t.name==='FIN'&&other?.name==='FIN'&&other.values.other===j&&e?.name==='EDGE');
       rows.push({fin:j,finRaw:t.values.node_id??null,edge:e.index,edgeRaw:e.values.node_id??null,
                  eNames:names.get(e.index)??[],v:vertex?.index??null,vRaw:vertex?.values.node_id??null,
                  opposite:peer?.index??null,oppositeRaw:peer?.values.node_id??null,peerNames:names.get(peer?.index)??[]});
       j=t.values.forward;
      }while(j!==first);
      loops.push({loop,rows});
    }
    assert.deepEqual(loops.map(x=>x.rows.length),expected);
    results.push({h,stream,source,owner,face:ptr,faceRaw:f.values.node_id,faceNames:names.get(ptr)??[],q,v,loops});
  }
 }
}
assert(!want.size&&results.length===933);
console.log(JSON.stringify(results.sort((a,b)=>a.h.localeCompare(b.h)||a.q-b.q)));
