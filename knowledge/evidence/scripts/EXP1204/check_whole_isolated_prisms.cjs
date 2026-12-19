'use strict';

// Build a six-face shell from the source side predictions and the native cap order.
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,source,prechecked]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),D=require(reader+'/src/display');
const {cross,dot,sub}=require(reader+'/src/geom/eval');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const V=new Map(JSON.parse(fs.readFileSync(prechecked,'utf8')).rows.filter(q=>q[10]).map(q=>[[q[0],q[1],q[4]].join(':'),q[10]]));
const W=new Map(), reports=[],counts={};
const typed=new DataView(new ArrayBuffer(4));
const pack=x=>{typed.setFloat32(0,x,true);return typed.getUint32(0,true);};
const key=a=>a.map(x=>x===0x80000000?0:x).join(':');
const div=a=>Array.from({length:a.length/3},(_,j)=>a.slice(j*3,j*3+3));
const keys=a=>[...new Set(div(a).map(key))].sort().join('|');
const bytes=a=>{const b=Buffer.alloc(a.length*4);for(const [i,x]of a.entries())b.writeUInt32LE(x,i*4);return b;};
const digest=a=>createHash('sha256').update(a).digest('hex');
const base=e=>e?.type==='trimmed'?base(e.basis):e;
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
function bump(k,n=1){counts[k]=(counts[k]??0)+n;}
function quad(m,f){
  if(f?.surface?.type!=='plane'||f.loops.length!==1||f.loops[0].coedges.length!==4)return null;
  const E=f.loops[0].coedges.map(q=>{
    const e=m.edges.get(q.edge);
    if(!e||base(e.curve)?.type!=='line'||e.v?.length!==2)return null;
    return q.sense?e.v:[e.v[1],e.v[0]];
  });
  if(E.some(q=>!q)||E.some((q,i)=>q[1]!==E[(i+1)%4][0]))return null;
  const v=E.map(x=>x[0]);
  if(new Set(v).size!==4)return null;
  const G=v.map(i=>m.vertices.get(i).p);
  const turns=G.map((a,i)=>dot(f.surface.n,cross(sub(G[(i+1)%4],a),sub(G[(i+2)%4],G[(i+1)%4]))));
  if(!turns.every(t=>t>1e-18)&&!turns.every(t=>t< -1e-18))return null;
  return G.map(v=>v.map(pack));
}
function chain(parsed,M,body){
  const all=new Map(parsed.nodes.map(n=>[n.index,n])),allowed=new Map(M.faces.filter(f=>f.body===body).map(f=>[f.id,f]));
  const shells=M.bodies.flatMap(b=>b.regions.filter(r=>r.type==='solid').flatMap(r=>r.shells))
                 .filter(s=>s.faces.length&&all.get(s.index)?.values.body===body);
  if(shells.length!==1||allowed.size!==6)return null;
  let a=all.get(shells[0].index)?.values.face;
  const seen=new Set(),result=[];
  while(a&&!seen.has(a)){
    const f=all.get(a);
    if(f?.type!==14||!allowed.has(f.values.node_id))return null;
    const element=allowed.get(f.values.node_id),v=quad(M,element);
    if(!v)return null;
    result.push([element.id,v]);
    seen.add(a);a=f.values.next;
  }
  return !a&&result.length===allowed.size&&new Set(result.map(x=>x[0])).size===allowed.size?result:null;
}
for(const r of JSON.parse(fs.readFileSync(source,'utf8')).rows){
  const [h,i,c,owner,,,,,n]=r;
  if(n!==4)continue;
  const q=V.get([h,i,owner].join(':'));
  if(!q)continue;
  if(!W.has(h))W.set(h,[]);W.get(h).push([r,q]);
}
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,f)),h=digest(raw),Q=W.get(h.slice(0,8));
  if(!Q)continue;W.delete(h.slice(0,8));
  const m=JSON.parse(z.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz')))),S=P.streams(raw,codec);
  const native=Object.fromEntries(Object.entries(S).filter(([n])=>!/(DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(n)));
  for(const [r,[stage,body,capFaces]]of Q){
    bump('sourceFourSidedContours');
    const [,i,c,owner,child,mode,rev,form,n,R]=r;
    const meta=m.streams.find(s=>s.id===i),name=meta.name,k0=name.replace(/-ResolvedFeatures$/,'-Partition');
    const legacy=/(^|\/)Config-0-ResolvedFeatures$/.test(name)&&m.streams.filter(s=>/Config-\d+-ResolvedFeatures$/.test(s.name)).length===1;
    const part=native[k0]??native[k0.split('/').at(-1)]??(legacy?native[name.replace(/Config-0-ResolvedFeatures$/,'Partition')]??native.Partition:null);
    if(!part)throw Error('selected native partition missing');
    const Bs=P.sections(part,0,codec).out,B=Bs[stage[0]];
    const rawPart=Buffer.from(B.body),head=XT.parse(rawPart,true);
    if(head.error)throw Error('selected native head unreadable');
    let parsed=head;
    if(stage[1]!==null){
      const candidates=[];
      const v=delta(Buffer.from(Bs[stage[0]+1].body),{bytes:rawPart,parsed:head},XT,(g,live)=>{
        if(g.id===stage[1])candidates.push({...head,nodes:[...live.values()]});
      });
      if(v.error||Object.keys(v.mismatch??{}).length||candidates.length!==1)throw Error('selected native replay missing');
      [parsed]=candidates;
    }
    let M,C;
    try{M=build(parsed);C=chain(parsed,M,body);}catch{C=null}
    if(!C){bump('noClosedSixQuadChain');continue;}
    const cap=new Set(capFaces.flat());
    if(cap.size!==2||!C.every(([id])=>M.faces.some(f=>f.id===id))){bump('noTwoNamedCaps');continue;}
    const sides=new Map();
    const points=new Map();
    for(const [P,at,v]of R){
      const q=keys(v);
      if(!sides.has(q))sides.set(q,[]);
      sides.get(q).push([P,at,v]);
      for(const p of div(v)){
        const k=key(p);
        if(!points.has(k))points.set(k,new Map());
        points.get(k).set(p.join(':'),p);
      }
    }
    const A=[],B0=[];
    let failed=false;
    for(const [id,G]of C){
      if(cap.has(id)){
        const corners=G.map(p=>[...(points.get(key(p))?.values()??[])]);
        if(corners.some(q=>q.length!==1)){failed=true;break;}
        const I=[2,3,1,1,3,0],nativeBits=I.flatMap(i=>G[i]),sourceBits=I.flatMap(i=>corners[i][0]);
        A.push([id,nativeBits,'cap']);B0.push([id,sourceBits,'cap']);
      }else{
        const q=sides.get(keys(G.flat()));
        if(q?.length!==1){failed=true;break;}
        A.push([id,q[0][2],'side']);B0.push([id,q[0][2],'side']);
      }
    }
    if(failed||A.filter(q=>q[2]==='cap').length!==2){bump('unmatchedSourceFace');continue;}
    bump('closedPrismPrediction');
    const plan=bytes(A.flatMap(q=>q[1])),planB=bytes(B0.flatMap(q=>q[1]));
    const mesh=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate).faces;
    const display=mesh.map(f=>Array.from(f.triangleIndices).flatMap(k=>[0,1,2].map(j=>pack(f.vertices[3*k+j]))));
    const actual=bytes(display.flat()),results=[];
    for(const [idx,v]of display.entries()){
      const q=A.map(([id,b,form],i)=>[i,id,b,form]).filter(([,id,b])=>keys(b)===keys(v));
      if(q.length!==1){results.push([idx,null,null,null,false,false]);continue;}
      const [i,id,a,form]=q[0],v0=bytes(v);
      results.push([idx,i,id,form,v0.equals(bytes(a)),v0.equals(bytes(B0[i][1]))]);
    }
    const sameFaceOrder=display.length===A.length&&results.every(r=>r[0]===r[1]);
    const allCapsNative=results.filter(r=>r[3]==='cap'&&r[4]).length===2;
    const allCapsSource=results.filter(r=>r[3]==='cap'&&r[5]).length===2;
    const allSides=results.filter(r=>r[3]==='side'&&r[4]).length===4;
    const exact=plan.equals(actual),exactB=planB.equals(actual);
    for(const [k,v]of Object.entries({sameFaceOrder,allCapsNative,allCapsSource,allSides,exact,exactB}))
      bump(k,+v);
    const model=Object.entries(S).find(([k,v])=>/ModelStamps$/i.test(k)&&v.length>=8)?.[1];
    const ds=Object.entries(S).find(([k,v])=>/DLUpdateStamp$/i.test(k)&&v.length>=4)?.[1];
    const stamps=[model?Buffer.from(model).readUInt32LE(4):null,ds?Buffer.from(ds).readUInt32LE(0):null];
    reports.push([h.slice(0,8),i,c,owner,child,mode,rev,form,stage,body,stamps,actual.length,plan.length,
      results,sameFaceOrder,allCapsNative,allCapsSource,allSides,exact,exactB,digest(plan),digest(planB),digest(actual)]);
  }
}
if(W.size)throw Error('fixture missing');
reports.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]);
console.log(JSON.stringify({counts,reports},null,1));
