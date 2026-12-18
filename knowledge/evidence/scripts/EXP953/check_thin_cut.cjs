'use strict';

// EXP-953. Check the named thin-cut walls and cap distances.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [root,maps,reader]=process.argv.slice(2).map(v=>p.resolve(v));

const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native'));
const G=require(p.join(reader,'src/geom/eval')),{delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9;

function attributes(parsed){
 const N=new Map(parsed.nodes.map(n=>[n.index,n])),bodies=new Map();
 for(const n of N.values()){
  if(n.type!==81||N.get(n.values.owner)?.name!=='BODY')continue;
  const key=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(key))continue;
  const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(v.length!==1)continue;
  if(!bodies.has(n.values.owner))bodies.set(n.values.owner,{});
  bodies.get(n.values.owner)[key]=v[0];
 }
 return bodies;
}

function scope(S,b){
 const F=S.faces.filter(f=>f.body===b),refs=new Map();
 for(const f of F)for(const q of f.loops)for(const c of q.coedges){
  if(!refs.has(c.edge))refs.set(c.edge,[]);
  refs.get(c.edge).push(f);
 }
 const E=[...refs.keys()].map(q=>S.edges.get(q)),V=new Map();
 for(const e of E)for(const x of e.v??[]){
  if(x)V.set(x,S.vertices.get(x).p);
 }
 return {E,V,refs};
}

const h='4803f393c2928c7ea77815e6bda2b3feb954190fb1f4b2448858d1b890ce6101';
const stream=9,ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),name=ix.streams[stream].name;
const targets=new Set([319,1471,1685]);
let raw;
for(const dir of ['test files original','test files new','test files online']){
 const path=p.join(root,dir);
 for(const f of fs.readdirSync(path,{recursive:true})){
  if(!f.toLowerCase().endsWith('.sldprt'))continue;
  const b=fs.readFileSync(p.join(path,f));
  if(createHash('sha256').update(b).digest('hex')===h)raw=b;
 }
}
const streams=P.streams(raw), b=Buffer.from(streams[name]);
const sections=P.sections(streams[name.replace(/-ResolvedFeatures$/,'-Partition')],0).out;
const scopes={319:[658475,667423],1471:[1482895,1493097],1685:[1617056,1626392]};
function read(o,n){
 const m=Buffer.concat([Buffer.from([255,254,255,n.length]),Buffer.from(n,'utf16le')]);
 const [s,t]=scopes[o],a=b.indexOf(m,s),v=a+m.length+22;
 assert(a>=s&&v+8<=t);
 assert.equal(b.subarray(v-6,v).toString('hex'),'fffeff000000');
 return {at:v,metres:b.readDoubleLE(v)};
}
const W=new Map(),Q=[];
function scan(S,id,to,segment){
 const a=attributes(S),match=[...a].filter(([,q])=>targets.has(q.LAST_BODY_MODIFYING_FEATURE_ID));
 const W0={S,id,to,segment,a};W.set(segment+':'+id,W0);
 for(const [j,v]of match)Q.push({body:j,owner:v.LAST_BODY_MODIFYING_FEATURE_ID,atom:v.ATOM_ID_2001,state:W0});
}
for(const [i,s]of sections.entries()){
 if(s.kind!=='partition')continue;
 const b=Buffer.from(s.body),base=XT.parse(b,true);
 assert(!base.error);
 scan(base,'final',null,i);
 if(sections[i+1]?.kind!=='deltas')continue;
 const d=delta(Buffer.from(sections[i+1].body),{bytes:b,parsed:base},XT,(g,live)=>{
  if(!g.prev&&g.header[4]===0)W.get(i+':final').to=g.id;
  scan({...base,nodes:[...live.values()]},g.id,g.to,i);
 });
 assert(!d.error&&!Object.keys(d.mismatch??{}).length);
}
function geom(M,body,W){
 const N=new Map(W.S.nodes.map(n=>[n.index,n])),tagged=new Map();
 for(const q of N.values()){
  if(q.type!==81||N.get(N.get(q.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
  const owner=N.get(q.values.owner);if(owner?.type!==14)continue;
  const ix=owner.values.section_node_id??owner.values.node_id;
  const v=q.values.fields.flatMap(x=>N.get(x)?.type===82?Array.from(N.get(x).values.values):[]);
  if(!tagged.has(ix))tagged.set(ix,[]);
  tagged.get(ix).push(v);
 }
 const K=scope(M,body),V=[...K.V],F=M.faces.filter(x=>x.body===body);
 return {V,F:F.map(f=>({id:f.id,displayId:f.displayId,surface:f.surface,claims:tagged.get(f.displayId)??[],
                        loops:f.loops.map(l=>l.coedges.map(c=>[c.edge,M.edges.get(c.edge)?.v]))})),
         E:K.E.map(e=>[e.id,e.v,e.curve]),owner:W.a.get(body)};
}
const rows=[];
function wall(f,j){
 const a=f.surface,b=j.surface;if(a.type!==b.type)return null;
 if(a.type==='plane'){
  if(G.norm(G.cross(a.n,b.n))>1e-12)return null;
  return Math.abs(G.dot(a.n,G.sub(a.p,b.p)));
 }
 if(a.type==='cylinder'){
  if(G.norm(G.cross(a.a,b.a))>1e-12||G.norm(G.cross(a.a,G.sub(a.p,b.p)))>T)return null;
  return Math.abs(a.r-b.r);
 }
 return null;
}
function names(f,k,o,i){return f.claims.some(v=>v[0]===k&&v[1]===o&&(i===undefined||v[4]===i));}
function owner(f,k,o){return f.claims.filter(v=>v[0]===k&&v[1]===o);}

for(const x of Q){
 const s=x.state,t=W.get(s.segment+':'+s.to),M=build(s.S);
 const own=geom(M,x.body,s);
 let before=[];
 if(t){
  const P=build(t.S);
  before=[...t.a].filter(([b,v])=>v.LAST_BODY_MODIFYING_FEATURE_ID==={319:305,1471:1592,1685:1670}[x.owner]).map(([b])=>geom(P,b,t));
 }
 const F=own.F,B=before.filter(q=>q.owner.LAST_BODY_MODIFYING_FEATURE_ID==={319:305,1471:1592,1685:1670}[x.owner]);
 assert.equal(B.length,1);
 const old=B[0].F, dims=Object.fromEntries((x.owner===319?['D1','D5','D6','D7']:x.owner===1471?['D1','D5','D6','D7','D19']:['D5','D6','D7']).map(n=>[n,read(x.owner,n)]));
 let check=[];
 if(x.owner===319){
  for(const f of F)for(const v of owner(f,78,319)){
   const same=old.filter(h=>names(h,81,305,v[4]));
   assert.equal(same.length,1); const w=wall(f,same[0]);
   assert(w!==null);
   const nearby=old.filter(h=>names(h,83,134)).map(h=>({face:h.id,delta:wall(f,h)})).filter(h=>h.delta!==null).sort((a,b)=>a.delta-b.delta).slice(0,1);
   check.push({kind:'wall',index:v[4],face:f.id,prior:same[0].id,surface:f.surface.type,metres:w,error:Math.abs(w-dims.D5.metres),nearby});
  }
  const a=F.filter(f=>names(f,40,319,1)),b=old.filter(f=>names(f,81,134,1));
  assert.equal(a.length,1);assert.equal(b.length,1);
  const n=wall(a[0],b[0]);assert(n!==null);
  check.push({kind:'cap',face:a[0].id,prior:b[0].id,metres:n,error:Math.abs(n-dims.D1.metres)});
 }
 if(x.owner===1471){
  const a=F.filter(f=>names(f,40,1471,0)), q=old.filter(f=>names(f,40,77,0));
  assert.equal(a.length,1);assert.equal(q.length,1);
  const v=wall(a[0],q[0]);assert(v!==null);
  check.push({kind:'capOffset',face:a[0].id,prior:q[0].id,metres:v,error:Math.abs(v-dims.D19.metres)});
 }
 if([1471,1685].includes(x.owner)){
  const cap=F.filter(f=>names(f,40,x.owner));
  assert.equal(cap.length,2);
  const sep=wall(...cap);assert(sep!==null);
  check.push({kind:'capPair',faces:cap.map(j=>j.id),metres:sep,sameNativeIdsInEarlierState:cap.filter(j=>old.some(h=>h.id===j.id&&wall(h,j)===0)).length,
              possibleValue:x.owner===1471?dims.D1.metres:dims.D6.metres+dims.D7.metres});
  for(const f of F.filter(f=>f.surface.type==='cylinder'&&names(f,74,x.owner))){
   const candidates=old.filter(h=>names(h,72,126)).map(h=>({face:h.id,metres:wall(f,h),signedRadiusChange:f.surface.r-h.surface.r})).filter(h=>h.metres!==null);
   check.push({kind:'wall',face:f.id,candidates,expected:dims.D5.metres});
  }
 }
 rows.push({owner:x.owner,atom:x.atom,body:x.body,state:s.id,prior:s.to,dims,check});
}
console.log(JSON.stringify(rows));
