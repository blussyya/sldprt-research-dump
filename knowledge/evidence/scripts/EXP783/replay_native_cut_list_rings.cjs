'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,maps,input]=process.argv.slice(2).map(x=>p.resolve(x));

const P=require(p.join(reader,'src/parasolid/partition.js'));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const W=new Map(),out=[],stats={};
const add=(k,v=1)=>stats[k]=(stats[k]??0)+v;

for(const r of JSON.parse(fs.readFileSync(input,'utf8')).rows){
 if(!W.has(r.id))W.set(r.id,[]);
 W.get(r.id).push(r);
}
function bodyAtoms(parsed,native){
 const N=new Map(native.map(n=>[n.index,n]));

 const SKIP=new Set(['node_id','attributes_groups','owner','next','previous','geometric_owner']);
 const TYPES=new Set([30,31,50,51,133]);
 const schemas=new Map(parsed.edits.map(e=>[e.type,e.fields]));
 const seen=new Map(),gcounts=new Map(),gerrors=[];
 function exact(v){
  if(typeof v==='number'){const B=Buffer.alloc(8);B.writeDoubleLE(v);return B.toString('hex');}
  if(Array.isArray(v))return v.map(exact);
  if(v===undefined)return null;
  return v;
 }
 function geometry(p,route=new Set()){
  if(!p)return null;
  if(seen.has(p))return seen.get(p);
  if(route.has(p)){gerrors.push(['cycle',p]);return ['cycle'];}
  const next=N.get(p);
  if(!next||!schemas.has(next.type)||!TYPES.has(next.type)){
    gerrors.push(['unknown',p,next?.type??null]);
    return ['unknown',next?.type??null];
  }
  const path=new Set(route);path.add(p);
  const result=[next.type];gcounts.set(next.type,(gcounts.get(next.type)??0)+1);
  for(const f of schemas.get(next.type)){
    if(SKIP.has(f.name))continue;
    const v=next.values[f.name];
    if(f.kind==='p')result.push([f.name,Array.isArray(v)?v.map(q=>geometry(q,path)):geometry(v,path)]);
    else result.push([f.name,exact(v)]);
  }
  seen.set(p,result);
  return result;
 }
 return bodyAtomsWithSignatures(parsed,native,geometry,gcounts,gerrors);
}

function bodyAtomsWithSignatures(parsed,native,geometry,gcounts,gerrors){
 const result=new Map();
 const N=new Map(native.map(n=>[n.index,n]));
 const bodyMods=new Map(),faceCounts=new Map();
 const graph=topology({...parsed,nodes:native});
 if(graph.errors.length)throw Error('native cut-list graph');
 const loops=new Map(graph.rings.map(o=>[o.loop,o.fins]));
 const ownerBody=x=>N.get(x.values.shell)?.values.body??N.get(x.values.front_shell)?.values.body;

 for(const f of native.filter(n=>n.type===14)){
  const owner=N.get(f.values.shell)?.values.body??N.get(f.values.front_shell)?.values.body;
  if(owner)faceCounts.set(owner,(faceCounts.get(owner)??0)+1);
 }
 for(const n of native.filter(v=>v.type===81)){
  const owner=N.get(n.values.owner);
  if(owner?.type!==12)continue;
  const def=N.get(n.values.definition),identifier=N.get(def?.values?.identifier);
  if(def?.type!==80||identifier?.type!==79)continue;
  const label=identifier.values.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(label))continue;
  const value=n.values.fields.flatMap(ref=>{
   const f=N.get(ref);
   return f?.type===82?Array.from(f.values.values??[]):[];
  });
  if(value.length!==1)continue;
  if(label==='LAST_BODY_MODIFYING_FEATURE_ID'){bodyMods.set(owner.index,value[0]);continue;}
  if(!result.has(value[0]))result.set(value[0],[]);
  const verts=new Map();
  for(const edge of native.filter(x=>x.type===16&&x.values.owner===owner.index)){
   const a=N.get(edge.values.fin), b=N.get(a?.values?.other);
   for(const f of [a,b]){
    const v=N.get(f?.values?.vertex),point=N.get(v?.values?.point);
    if(v?.type!==18||!Array.isArray(point?.values?.pvec))continue;
    verts.set(v.index,point.values.pvec);
   }
  }

  function faceShape(face,shift,reverse,analytic=false){
    const surface=N.get(face.values.surface);
    if(!surface)throw Error('cut-list surface pointer');
    const parts=[];
    for(let k=face.values.loop;k;k=N.get(k).values.next){
      const fs=loops.get(k);
      if(!fs?.length)throw Error('cut-list native loop');
      const Y=fs.map(j=>{
        const fin=N.get(j),v=N.get(fin.values.vertex),point=N.get(v?.values?.point);
        const edge=N.get(fin.values.edge),curve=N.get(edge?.values?.curve);
        if(!point?.values?.pvec)throw Error('cut-list fin point at '+j);
        const bytes=Buffer.alloc(24);
        point.values.pvec.forEach((x,i)=>bytes.writeDoubleLE(i===0&&shift?x+shift:x,8*i));
        return JSON.stringify([bytes.toString('hex'),analytic?geometry(curve?.index??0):curve?.type??0,fin.values.sense]);
      });
      if(reverse)Y.reverse();
      const rotations=Y.map((_,j)=>Y.slice(j).concat(Y.slice(0,j)).join('/'));
      parts.push(rotations.sort()[0]);
    }
    return [analytic?geometry(surface.index):surface.type,face.values.sense,parts.sort()];
  }
  const faces=native.filter(x=>x.type===14&&ownerBody(x)===owner.index);
  const fp=![101,102,103,104,105,107,108].includes(value[0])?[]:[...[0,1e-6].map(shift=>faces.map(f=>JSON.stringify(faceShape(f,shift,false))).sort()),
            faces.map(f=>JSON.stringify(faceShape(f,0,true))).sort(),
            faces.map(f=>JSON.stringify(faceShape(f,0,false,true))).sort(),
            [...gcounts],gerrors];
  result.get(value[0]).push([owner.index,owner.values.body_type,n.index,null,faceCounts.get(owner.index)??0,[...verts.values()],fp]);


 }
 for(const rows of result.values())for(const r of rows)r[3]=bodyMods.get(r[0])??null;
 return result;
}
const required={moCompSolidBody_c:1,moCompSurfaceBody_c:3,moCompWireBody_c:2};
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(dir,rel)),sha=createHash('sha256').update(raw).digest('hex'),d=sha.slice(0,8);
  if(!W.has(d))continue;
  const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
  if(M.sha!==sha)throw Error('fixture identity');
  const streams=P.streams(raw);

  for(const rows of W.get(d)){
   const cfg=rows.name,name=cfg+'-ResolvedFeatures';
   const i=M.streams.findIndex(s=>s.name===name&&s.type==='Config-N-ResolvedFeatures');
   if(i<0||M.version!==7000)throw Error('legacy cfg scope');
   const saved=rows.cutList[2];
   const canonical=cfg+'-Partition',b=streams[canonical];
   if(!b){add('configurationWithNoOwnPartition');continue;}
   const parts=P.sections(b,0).out,native=[];
   for(let j=0;j<parts.length;j++){
    if(parts[j].kind!=='partition')continue;
    const raw=Buffer.from(parts[j].body),X=xt.parse(raw,true);
    if(X.error)throw Error('legacy native partition parse');
    native.push(['final',null,bodyAtoms(X,X.nodes)]);
    const nxt=parts[j+1];
    if(nxt?.kind!=='deltas')continue;
    const snapshots=[];
    const q=delta(Buffer.from(nxt.body),{bytes:raw,parsed:X},xt,(stage,live)=>snapshots.push([
        stage.header[4]?'fork':'main',stage.id,bodyAtoms(X,[...live.values()])
    ]));
    if(q.error||Object.keys(q.mismatch??{}).length)throw Error('legacy native history replay');
    native.push(...snapshots);
   }

   add('nativeStates',native.length);
   const checks=[];
   for(const [state,n,B] of native){
    const matched=saved.map(x=>[x,(B.get(x)??[]).filter(r=>r[1]===1)]);
    const ids=[...B].flatMap(([k,v])=>v.some(r=>r[1]===1)?[k]:[]).sort((a,b)=>a-b);
    if(matched.every(q=>q[1].length===1))add('allNamedAtomsHaveUniqueSolidOwner');
    if(state==='final')add('finalAtomsInList',matched.filter(q=>q[1].length===1).length);
    checks.push([state,n,ids,matched]);
   }
   out.push([d,i,cfg,saved,checks]);

  }
  W.delete(d);
 }
}
if(W.size)throw Error('missing a selected part');
console.log(JSON.stringify({counts:stats,rows:out.sort()},null,2));
