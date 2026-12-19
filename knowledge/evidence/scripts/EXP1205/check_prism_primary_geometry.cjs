'use strict';

const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,whole]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),D=require(reader+'/src/display');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const W=new Map(), counts={}, rows=[];
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const u=new DataView(new ArrayBuffer(4));
function bits(x){u.setFloat32(0,x,true);return u.getUint32(0,true);}
const pk=p=>p.map(x=>x===0x80000000?0:x).join(':');
const tuples=v=>Array.from({length:v.length/3},(_,i)=>v.slice(i*3,i*3+3));
const key=v=>[...new Set(tuples(v).map(pk))].sort().join('|');
const base=e=>e?.type==='trimmed'?base(e.basis):e;
function bump(k,n=1){counts[k]=(counts[k]??0)+n;}
for(const r of JSON.parse(fs.readFileSync(whole,'utf8')).reports){
  if(!W.has(r[0]))W.set(r[0],[]);
  W.get(r[0]).push(r);
}
function quad(f,M){
  if(f.surface?.type!=='plane'||f.loops.length!==1||f.loops[0].coedges.length!==4)return null;
  const v=f.loops[0].coedges.map(q=>{
    const e=M.edges.get(q.edge);
    if(!e||base(e.curve)?.type!=='line'||e.v?.length!==2)return null;
    return q.sense?e.v:[e.v[1],e.v[0]];
  });
  if(v.some(x=>!x)||v.some((x,j)=>x[1]!==v[(j+1)%4][0])||new Set(v.map(x=>x[0])).size!==4)return null;
  const p=v.map(x=>M.vertices.get(x[0])?.p);
  if(p.some(x=>!x))return null;
  return [2,3,1,1,3,0].flatMap(i=>p[i].map(bits));
}
function attrs(parsed){
  const N=new Map(parsed.nodes.map(n=>[n.index,n])),info=new Map();
  for(const a of N.values()){
    if(a.type!==81||N.get(a.values.owner)?.type!==12)continue;
    const name=N.get(N.get(a.values.definition)?.values.identifier)?.values.string;
    if(name!=='BODY_IN_LIGHTWEIGHT_PERM'&&name!=='LAST_BODY_MODIFYING_FEATURE_ID')continue;
    const words=a.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
    if(words.length!==1)continue;
    const j=a.values.owner;
    if(!info.has(j))info.set(j,{});
    info.get(j)[name==='BODY_IN_LIGHTWEIGHT_PERM'?'visible':'modifier']=words[0];
  }
  return info;
}
function meshWitness(parsed,display,body=null){
  if(!parsed||parsed.error)return null;
  let M;try{M=build(parsed);}catch{return null;}
  const U=new Map(),A=attrs(parsed);
  const fs=M.faces.filter(f=>body===null||f.body===body);
  for(const f of fs){
    const v=quad(f,M);
    if(!v)continue;
    const id=key(v);
    if(!U.has(id))U.set(id,[]);
    U.get(id).push([f.id,f.body,v]);
  }
  const matched=[];
  for(const [i,v]of display){
    const k=U.get(key(v))??[];
    if(k.length!==1)continue;
    const [id,body,points]=k[0];
    matched.push([i,id,body,points.every((x,j)=>x===v[j]),A.get(body)?.modifier??null]);
  }
  return {faces:fs.length,coveredQuads:matched.length,exactQuads:matched.filter(x=>x[3]).length,
          bodies:[...new Set(fs.map(f=>f.body))].map(i=>[i,A.get(i)?.visible??null,A.get(i)?.modifier??null]),
          hidden:parsed.hidden??[],matched};
}
function state(S,name,j,g){
  const payload=S[name]??S[name.split('/').at(-1)];
  if(!payload)return null;
  const parts=P.sections(payload,0,codec).out;
  const bytes=Buffer.from(parts[j].body),parsed=XT.parse(bytes,true);
  if(parsed.error)return null;
  if(g===null)return parsed;
  if(parts[j+1]?.kind!=='deltas')return null;
  const R=[];
  const r=delta(Buffer.from(parts[j+1].body),{bytes,parsed},XT,(q,live)=>{
    if(q.id===g)R.push({...parsed,nodes:[...live.values()]});
  });
  return !r.error&&!Object.keys(r.mismatch??{}).length&&R.length===1?R[0]:null;
}
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,f)),h=createHash('sha256').update(raw).digest('hex'),Q=W.get(h.slice(0,8));
  if(!Q)continue;W.delete(h.slice(0,8));
  const ix=JSON.parse(z.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz')))),S=P.streams(raw,codec);
  const native=Object.fromEntries(Object.entries(S).filter(([k])=>!/(DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  const mesh=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate),display=[];
  for(const [j,f]of mesh.faces.entries()){
    if(f.triangleIndices.length!==6)continue;
    const v=Array.from(f.triangleIndices).flatMap(i=>[0,1,2].map(k=>bits(f.vertices[i*3+k])));
    if(new Set(tuples(v).map(pk)).size===4)display.push([j,v]);
  }
  let primaryName=null,primary=null;
  try{
    primaryName=P.extractPrimary(raw,native,codec).name;
    primary=P.assemble(native,primaryName,codec,{}).parsed;
  }catch{}
  for(const r of Q){
    const [sh,i,c,own,child,mode,rev,form,stage,body,stamps]=r;
    const n=ix.streams.find(s=>s.id===i).name;
    const requested=n.replace(/-ResolvedFeatures$/,'-Partition');
    const name=native[requested]?requested:native[requested.split('/').at(-1)]?requested.split('/').at(-1):n.replace(/Config-0-ResolvedFeatures$/,'Partition');
    const selected=state(native,name,...stage);
    let other=null;
    if(primaryName!==null&&primaryName===name)other=primary;
    else if(native[name])try{other=P.assemble(native,name,codec,{}).parsed;}catch{}
    const witness=meshWitness(selected,display,body);
    const ownPrimary=meshWitness(other,display);
    const active=meshWitness(primary,display);
    const info=selected?attrs(selected).get(body):null;
    bump('files');bump('selectedBodyExplicitlyHidden',+(info?.visible===0));
    bump('withSavedQuads',+Boolean(display.length));
    bump('sameNumericConfiguration',+(name===primaryName));
    bump('activeConfigurationDiffers',+(primaryName!==null&&name!==primaryName));
    bump('wholeDisplayExact',+r[18]);
    if(witness&&active){
      bump('primaryMoreThanSelectedExact',+(active.exactQuads>witness.exactQuads));
      bump('allEligibleDisplayQuadsFitActive',+(display.length>0&&active.exactQuads===display.length));
      bump('allEligibleOnlyActive',+(display.length>0&&active.exactQuads===display.length&&witness.exactQuads<display.length));
    }
    rows.push([sh,i,c,own,stage,body,info??null,stamps,r[18],mesh.faces.length,display.length,
               mesh.errors?.length??0,mesh.rejected?.length??0,name,primaryName,witness,ownPrimary,active]);
  }
}
if(W.size)throw Error('fixture missing');
rows.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]);
console.log(JSON.stringify({counts,rows},null,1));
