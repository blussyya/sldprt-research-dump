'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateSync,inflateRawSync}=require('node:zlib');
const [R,S,root,scope]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const sha=b=>createHash('sha256').update(b).digest('hex');
const all=JSON.parse(fs.readFileSync(scope)).rows;
const pin=all.filter(x=>x.excluded?.some(r=>r[0]==='primary'));
assert.equal(pin.length,1);
const q=pin[0],h=q.h;
const candidates=fs.readdirSync(root,{recursive:true}).filter(n=>/\.sldprt$/i.test(n)).map(n=>path.join(root,n));
let data=null;
for(const f of candidates){
 const b=fs.readFileSync(f);
 if(sha(b)===h){data=b;break;}
}
assert(data);
const A=L.archive(data);assert.equal(A.code,q.code);
function select(n){
 const v=A.names.filter(s=>new RegExp('^(?:Contents/)?'+n+'$','i').test(s));
 assert.equal(v.length,1);
 return A.read(v[0]);
}
const H=select('Header2');
const out={h,code:q.code,selected:q.sel.selected,states:[]};
function ownFace(f,N){
 const targets=new Set();
 for(const [slot,head,next,prev]of [['shell','face','next','previous'],['front_shell','front_face','next_front','previous_front']]){
  const sh=N.get(f.values[slot]), rg=N.get(sh?.values.region);
  if(sh?.name!=='SHELL'||rg?.name!=='REGION')return null;
  const owners=[sh.values.body,rg.values.body].filter(Boolean);
  if(!owners.length||owners.some(i=>N.get(i)?.name!=='BODY'))return null;
  owners.forEach(i=>targets.add(i));
  const seen=new Set(); let v=sh.values[head],last=0;
  for(;v;){
   const a=N.get(v);
   if(!a||a.name!=='FACE'||seen.has(v)||a.values[slot]!==sh.index||a.values[prev]!==last)return null;
   seen.add(v);last=v;v=a.values[next];
  }
  if(!seen.has(f.index))return null;
 }
 return targets.size===1?[...targets][0]:null;
}
out.ordinaryIds=A.names.flatMap(n=>{
 const m=/^(?:Contents\/)?Config-(\d+)-Partition$/i.exec(n);
 return m?[Number(m[1])]:[];
}).sort((a,b)=>a-b);
out.localIds=A.names.flatMap(n=>{
 const m=/^(?:Contents\/)?Config-(\d+)-FeatureBodies\/LocalBodies$/i.exec(n);
 return m?[Number(m[1])]:[];
}).sort((a,b)=>a-b);
assert.deepEqual(out.ordinaryIds,[q.sel.selected]);
for(const c of out.ordinaryIds){
 const primary=select('Config-'+c+'-Partition'),header=select('Config-'+c+'-ModelHeader');
 const s=P.sections(primary,0,{inflate:inflateSync,inflateRaw:inflateRawSync});
 assert(!s.error&&s.out[0]?.kind==='partition');
 const bytes=Buffer.from(s.out[0].body),g=X.parse(bytes,true);
 assert(!g.error&&g.terminated&&g.consumed===g.total);
 const N=new Map(g.nodes.map(n=>[n.index,n])),world=g.nodes.filter(n=>n.name==='WORLD');
 assert.equal(world.length,1);
 const visited=new Set();let p=world[0].values.body,last=0;
 while(p){
  const n=N.get(p);
  assert(n?.name==='BODY'&&!visited.has(p)&&n.values.previous===last);
  visited.add(p);last=p;p=n.values.next;
 }
 const attr=new Map(),checked=new Set(['BODY_IN_LIGHTWEIGHT_PERM','ATOM_ID_2001']);
 for(const x of g.nodes){
  if(x.name!=='ATTRIBUTE'||!visited.has(x.values.owner))continue;
  const d=N.get(x.values.definition),key=N.get(d?.values.identifier);
  if(d?.name!=='ATTRIB_DEF'||key?.name!=='ATT_DEF_ID'||!checked.has(key.values.string))continue;
  const v=x.values.fields.map(i=>N.get(i)).filter(n=>n?.name==='INT_VALUES');assert.equal(v.length,1);
  assert(v[0]?.name==='INT_VALUES'&&v[0].values.values.length===1);
  const z=g.spans.find(p=>p.node===v[0].index&&p.label==='INT_VALUES.values');
  assert(z&&z.end-z.start===4&&v[0].start<=z.start&&z.end<=v[0].end);
  const read=g.header.littleEndian?bytes.readInt32LE(z.start):bytes.readInt32BE(z.start);
  assert.equal(read,v[0].values.values[0]);
  const ys=attr.get(x.values.owner)??[];
  ys.push([key.values.string,read,z.start,z.end]);attr.set(x.values.owner,ys);
 }
 const faceRows=g.nodes.filter(n=>n.name==='FACE').map(n=>{
  const owner=ownFace(n,N);
  assert(visited.has(owner));
  const t=N.get(n.values.surface);
  const prec=g.spans.find(s=>s.node===n.index&&s.label==='FACE.tolerance');
  assert(prec&&prec.end-prec.start===8);
  return {id:n.index,type:t?.name??null,owner,precision:n.values.tolerance===null?'sentinel':'non-null'};
 });
 const bodies=[...visited].map(i=>{
  const n=N.get(i),a=attr.get(i)??[],faces=faceRows.filter(f=>f.owner===i);
  const members=a.filter(q=>q[0]==='BODY_IN_LIGHTWEIGHT_PERM').map(z=>z.slice(1));
  const atoms=a.filter(q=>q[0]==='ATOM_ID_2001').map(z=>z[1]);
  return {id:i,bodyType:n.values.body_type,members,atoms,faces};
 });
 out.states.push({cfg:c,headerEqual:header.equals(H),ordinary:sha(primary),expanded:sha(bytes),bodies,faces:faceRows.length});
}
assert.deepEqual(out.states.filter(r=>r.headerEqual).map(r=>r.cfg),q.sel.matching);
const chosen=out.states.find(r=>r.cfg===q.sel.selected);
assert.equal(chosen.bodies.filter(b=>b.members.length===1&&b.members[0][0]===0).length,4);
assert.equal(chosen.bodies.filter(b=>b.members.length===1&&b.members[0][0]===0).flatMap(b=>b.faces).length,4);
assert.equal(chosen.faces,q.primaryFaces+4);
console.log(JSON.stringify(out));
