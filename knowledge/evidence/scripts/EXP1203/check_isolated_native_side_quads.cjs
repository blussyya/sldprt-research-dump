'use strict';

// The saved model partition is a witness, never an input to the side prediction.
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,source,prechecked]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native');
const {dist}=require(reader+'/src/geom/eval');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const V=new Map(JSON.parse(fs.readFileSync(prechecked,'utf8')).rows.filter(q=>q[10]).map(q=>[[q[0],q[1],q[4]].join(':'),q[10]]));
const W=new Map(),out=[],counts={};
const b0=new DataView(new ArrayBuffer(4));
function u32(x){b0.setFloat32(0,x,true);return b0.getUint32(0,true);}
function f32(x){b0.setUint32(0,x,true);return b0.getFloat32(0,true);}
const signedZero=x=>x===0x80000000?0:x;
const key=p=>p.map(signedZero).join(':');
const base=e=>e?.type==='trimmed'?base(e.basis):e;
function positions(bits){
  const out=new Map();
  for(let j=0;j<bits.length;j+=3){
    const q=bits.slice(j,j+3);
    out.set(key(q),q.map(f32));
  }
  return [...out.values()];
}
function nativeQuad(f,M){
  if(f.surface?.type!=='plane'||f.loops.length!==1||f.loops[0].coedges.length!==4)return null;
  const e=f.loops[0].coedges.map(q=>M.edges.get(q.edge));
  if(e.some(x=>base(x?.curve)?.type!=='line'||x.v?.length!==2))return null;
  const U=[...new Set(e.flatMap(x=>x.v))];
  if(U.length!==4)return null;
  const v=U.map(i=>M.vertices.get(i)?.p);
  return v.every(Boolean)?v:null;
}
function bump(k,n=1){counts[k]=(counts[k]??0)+n;}
for(const r of JSON.parse(fs.readFileSync(source,'utf8')).rows){
  const [h,i,c,owner]=r;const ref=V.get([h,i,owner].join(':'));
  bump('predictedExtrusions');
  if(!ref)continue;
  if(!W.has(h))W.set(h,[]);
  W.get(h).push([r,ref]);
}
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,f)),h=createHash('sha256').update(raw).digest('hex'),L=W.get(h.slice(0,8));
  if(!L)continue;W.delete(h.slice(0,8));
  const S=P.streams(raw),M=JSON.parse(z.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz'))));
  for(const [r,[stage,body]]of L){
    const [sh,i,c,owner,child,,,form,n,quads]=r;
    const meta=M.streams.find(s=>s.id===i),name=meta.name,key0=name.replace(/-ResolvedFeatures$/,'-Partition');
    const legacy=/(^|\/)Config-0-ResolvedFeatures$/.test(name)&&M.streams.filter(s=>/Config-\d+-ResolvedFeatures$/.test(s.name)).length===1;
    const archive=S[key0]??S[key0.split('/').at(-1)]??(legacy?S[name.replace(/Config-0-ResolvedFeatures$/,'Partition')]??S.Partition:null);
    if(!archive)throw Error('verified native partition missing');
    const blocks=P.sections(archive,0).out,block=blocks[stage[0]];
    const bytes=Buffer.from(block.body),parsed=XT.parse(bytes,true);
    if(parsed.error)throw Error('verified native head missing');
    let scene=null;
    if(stage[1]===null){scene=build(parsed);}
    else{
      const checks=[];
      const r0=delta(Buffer.from(blocks[stage[0]+1].body),{bytes,parsed},XT,(g,live)=>{
        if(g.id===stage[1])checks.push(build({...parsed,nodes:[...live.values()]}));
      });
      if(r0.error||Object.keys(r0.mismatch??{}).length||checks.length!==1)throw Error('verified native replay missing');
      [scene]=checks;
    }
    const F=scene.faces.filter(f=>f.body===body).map(f=>[f.id,nativeQuad(f,scene)]).filter(v=>v[1]);
    const checks=[];
    for(const [id,at,p]of quads){
      const a=positions(p);
      const tolerance=Math.max(2e-9,Math.max(...a.flat().map(Math.abs))*2e-7);
      const tol=[],strict=[];
      for(const [f,v]of F){
        if(!a.every(x=>v.some(y=>dist(x,y)<=tolerance))||!v.every(x=>a.some(y=>dist(x,y)<=tolerance)))continue;
        tol.push(f);
        if(a.map(p=>key(p.map(u32))).sort().join('/')===v.map(p=>key(p.map(u32))).sort().join('/'))strict.push(f);
      }
      checks.push([id,at,tol,strict]);
      bump('nativeComparedSide');bump('uniqueNativeFootprint',+(tol.length===1));bump('uniqueNativeFloat32Corners',+(strict.length===1));
    }
    bump('nativeComparedExtrusions');
    bump('nativeAllSidesTolerance',+checks.every(r=>r[2].length===1));
    bump('nativeAllSidesFloat32',+checks.every(r=>r[3].length===1));
    out.push([sh,i,c,owner,child,form,n,stage,checks]);
  }
}
if(W.size)throw Error('fixture missing');
out.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]);
console.log(JSON.stringify({counts,rows:out},null,1));
