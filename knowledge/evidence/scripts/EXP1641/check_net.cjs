'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateSync,inflateRawSync}=require('node:zlib');
const [R,S,F]=process.argv.slice(2).map(p=>path.resolve(p));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole');
const H=require(R+'/src/container/history'),P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const sha=b=>createHash('sha256').update(b).digest('hex');
const raw=fs.readFileSync(F),file=sha(raw),A=L.archive(raw);
assert.equal(path.basename(F,'.sldprt'),file);
const rawDirectory=A.ole?O.read(raw).entries:Z.readDirectory(raw);
const directory=rawDirectory.filter(x=>!A.ole||x.type===2);
const byName=new Map(directory.map((entry,i)=>[entry.name,i]));
const version=H.saved(A.names,n=>{assert(/(?:^|\/)History$/i.test(n));return A.read(n);});
const save=version.version??version.history.at(-1)?.version;
assert(save>0);
const decl=Buffer.from([255,255,1,0,18,0,...Buffer.from('faceRadiusObject_c')]);
const releasePrefix=Buffer.from('ffff000003ffffffff00000000000080bf','hex');
const windows=[];
for(const n of A.names){
 const m=/^(?:Contents\/)?Config-(\d+)-ResolvedFeatures$/i.exec(n);
 if(!m)continue;
 const ent=directory[byName.get(n)],config=Number(m[1]);
 assert(ent&&ent.name===n);
 const b=A.ole?Buffer.from(O.read(raw).stream(ent)):inflateRawSync(raw.subarray(ent.dataStart,ent.dataStart+ent.compSize),{maxOutputLength:ent.size});
 if(!A.ole){assert.equal(b.length,ent.size);assert.equal(Z.crc32(b),ent.crc);}
 for(let at=b.indexOf(decl);at>=0;at=b.indexOf(decl,at+1)){
  if(at<96||at+81>b.length||b.readUInt32LE(at+73)!==save
      ||!b.subarray(at+42,at+42+releasePrefix.length).equals(releasePrefix))continue;
  const candidates=[-68,-96].flatMap(d=>{
   const p=at+d,tag=b.readUInt16LE(p),ctx=b.readUInt16LE(p+2),ref=b.readUInt16LE(p+4),doc=b.readUInt16LE(p+6);
   if(tag<0x8000||tag>=0xffff||ctx||ref<0x8000||ref>=0xffff||!doc||doc>=0x8000)return [];
   return [{p,d,b,owner:b.readUInt32LE(p+8),stamp:b.readUInt32LE(p+12),
            suffix:[16,20,24].map(x=>b.readInt32LE(p+x))}];
  });
  windows.push({at,config,stream:byName.get(n),directoryIndex:rawDirectory.indexOf(ent),rfDigest:sha(b),candidates});
 }
}
assert.equal(save,11000);assert.equal(windows.length,1);
const parts=[];
for(const n of A.names){
 const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);
 if(!m)continue;
 const config=Number(m[1]??0),src=A.read(n);
 const z=P.sections(src,0,{inflate:inflateSync,inflateRaw:inflateRawSync});
 if(z.error){parts.push({config,stream:byName.get(n),error:'sections refused',states:[]});continue;}
 const states=[],errors=[],primary=z.out.findIndex(x=>x.kind==='partition');
 for(const [i,s] of z.out.entries()){
  if(s.kind!=='partition')continue;
  const bytes=Buffer.from(s.body),parse=X.parse(bytes,true);
  if(parse.error||!parse.terminated||parse.consumed!==parse.total){errors.push([i,'parse']);continue;}
  const temp=[['base',parse.nodes]];
  if(z.out[i+1]?.kind==='deltas'){
   const D=delta(Buffer.from(z.out[i+1].body),{bytes,parsed:parse},X,(g,L)=>temp.push([g.id,[...L.values()]]));
   if(D.error||Object.keys(D.mismatch??{}).length){errors.push([i,'replay']);continue;}
  }
  for(const [stage,nodes] of temp){
   const M=new Map(nodes.map(x=>[x.index,x])),faces=[],edges=[],allFaces=[];
   const inv={rawFaces:0,rawEdges:0,attributeNodes:0,recognizedFaceIds:0,shapeCount:{},shellShape:{},recognizedEdgeIds:0,untypedDefinitions:0,lastBodyModifier:0};
   const membership=new Map(L.bodies({nodes}).map(b=>[b.ptr,b.member]));
   for(const a of nodes){
    if(a.name==='FACE')inv.rawFaces++;
    if(a.name==='EDGE')inv.rawEdges++;
    if(a.type!==81)continue;
    inv.attributeNodes++;
    const vv=M.get(M.get(a.values.definition)?.values.identifier)?.values.string;
    const k=Array.isArray(vv)?vv.join(''):vv;
    if(k==='FACE_ID_2001')inv.recognizedFaceIds++;
    if(k==='EDGE_ID_2001')inv.recognizedEdgeIds++;
    if(k==='LAST_BODY_MODIFYING_FEATURE_ID')inv.lastBodyModifier++;
    if(!k)inv.untypedDefinitions++;
    if(k!=='FACE_ID_2001'&&k!=='EDGE_ID_2001')continue;
    const f=M.get(a.values.owner),q=Array.from(M.get(a.values.fields?.[2])?.values?.values??[]);
    if(k==='FACE_ID_2001'){
     const shape=JSON.stringify([f?.name??null,a.values.fields.map(x=>{const n=M.get(x);return [n?.name??null,n?.values?.values?.length??null];}),q.length]);
     inv.shapeCount[shape]=(inv.shapeCount[shape]??0)+1;
    }
    if(q.length<5||f?.name!==(k==='FACE_ID_2001'?'FACE':'EDGE'))continue;
    const s1=M.get(f.values.shell),s2=M.get(f.values.front_shell);
    if(k==='FACE_ID_2001'){
     const shape=JSON.stringify([s1?.name??null,s2?.name??null,M.get(s1?.values.body)?.name??null,M.get(s2?.values.body)?.name??null,
           M.get(f.values.owner)?.name??null,s1?.values.body===s2?.values.body,q[3]]);
     inv.shellShape[shape]=(inv.shellShape[shape]??0)+1;
    }
    const owners=[s1,s2].filter(s=>s?.name==='SHELL'&&M.get(s.values.body)?.name==='BODY').map(s=>s.values.body);
    const bodies=[...new Set(owners)];
    if(k==='FACE_ID_2001'&&bodies.length!==1)continue;
    const body=k==='FACE_ID_2001'?bodies[0]:f.values.owner;
    if(M.get(body)?.name!=='BODY')continue;
    const name={body,member:membership.get(body)??null,entity:f.index,entityId:f.values.node_id,carrier:M.get(f.values.surface??f.values.curve)?.name??null,q};
    if(k==='FACE_ID_2001')allFaces.push(name);
    if(q[3]===0)(k==='FACE_ID_2001'?faces:edges).push(name);
   }
   states.push({i,stage,primary:i===primary&&stage==='base',faces,edges,allFaces,inv});
  }
 }
 parts.push({config,stream:byName.get(n),states,errors,scope:/^(?:Contents\/)?Partition$/i.test(n)?'bare Partition':'numbered'});
}
const w=windows[0],own=parts.filter(p=>p.config===w.config);
assert.equal(own.length,1);
const results=[];
for(const k of w.candidates){
 const widths=(r,d,bytes)=>{
  const p=k.p+8+d;
  return r.q.length===4+bytes/4&&r.q[1]===k.b.readUInt32LE(p)&&(r.q[2]>>>0)===k.b.readUInt32LE(p+4)
       &&r.q.slice(4).every((v,i)=>v===k.b.readInt32LE(p+8+4*i));
 };
 const prefix=(r,n)=>r.q[1]===k.owner&&(r.q[2]>>>0)===k.stamp&&r.q.length>=4+n&&r.q.slice(4,4+n).every((v,i)=>v===k.suffix[i]);
 const stateProof=parts.flatMap(part=>part.states.map(s=>{
  const F=s.faces.filter(r=>widths(r,0,12)),E=s.edges.filter(r=>widths(r,0,12));
  const suffixShifts=[-4,-2,2,4].map(d=>s.faces.filter(r=>r.q[1]===k.owner&&(r.q[2]>>>0)===k.stamp
     &&r.q.length===7&&r.q.slice(4).every((v,i)=>v===k.b.readInt32LE(k.p+16+d+4*i))).length);
  return {scope:part.config,section:s.i,state:s.stage,primary:s.primary,suffixShifts,
    countedFaceNames:s.faces.length,
    sameOwner:s.allFaces.filter(r=>r.q[1]===k.owner).length,
    sameOwnerAndSecond:s.allFaces.filter(r=>r.q[1]===k.owner&&(r.q[2]>>>0)===k.stamp).length,
    sameOwnerAndSuffix:s.allFaces.filter(r=>r.q[1]===k.owner&&r.q.length===7&&r.q.slice(4).every((v,i)=>v===k.suffix[i])).length,
    widthCounts:[4,8,12,16].map(z=>s.faces.filter(r=>widths(r,0,z)).length),
    prefixCounts:[1,2,3].map(z=>s.faces.filter(r=>prefix(r,z)).length),
    shiftedCounts:[-4,-2,2,4].map(d=>s.faces.filter(r=>widths(r,d,12)).length),
    faces:F.map(({q,...r})=>({...r,type:q[0]})).sort((a,b)=>a.body-b.body||a.entity-b.entity),
    edges:E.map(({q,...r})=>({...r,type:q[0]})).sort((a,b)=>a.body-b.body||a.entity-b.entity)};
 }));
 results.push({at:k.p,relative:k.d,scope:w.config,stateProof});
}
const b=w.candidates[0].b,control=[];
for(let p=w.at-512;p<w.at+512;p++){
 const tag=b.readUInt16LE(p),ctx=b.readUInt16LE(p+2),ref=b.readUInt16LE(p+4),doc=b.readUInt16LE(p+6);
 if(tag<0x8000||tag>=0xffff||ctx||ref<0x8000||ref>=0xffff||!doc||doc>=0x8000)continue;
 const owner=b.readUInt32LE(p+8),second=b.readUInt32LE(p+12),W=[16,20,24].map(x=>b.readInt32LE(p+x));
 const states=own[0].states.flatMap(s=>{
  const hits=s.faces.filter(r=>r.q.length===7&&r.q[1]===owner&&(r.q[2]>>>0)===second&&r.q.slice(4).every((v,i)=>v===W[i]));
  return hits.length?[{stage:s.stage,primary:s.primary,faces:hits.map(({q,...r})=>({...r,type:q[0]}))}]:[];
 });
 if(states.length&&!w.candidates.some(x=>x.p===p))control.push({at:p,states});
}
console.log(JSON.stringify({file,save,container:A.ole?'OLE2':'modern',config:w.config,rfSlot:w.stream,rfDirectoryIndex:w.directoryIndex,rfDigest:w.rfDigest,
  declaration:w.at,prefixAt:w.at+42,prefixBytes:releasePrefix.length,releaseAt:w.at+73,positiveControls:control,parts:parts.map(p=>({config:p.config,slot:p.stream,scope:p.scope,
  states:p.states.length,errors:p.errors??[p.error],inventory:p.states.map(s=>[s.stage,s.inv])})),results}));
