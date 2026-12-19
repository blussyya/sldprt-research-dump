'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,source,witness]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),G=require(reader+'/src/geom/eval');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const pack=new DataView(new ArrayBuffer(4));
const f32=x=>{pack.setFloat32(0,x,true);return pack.getUint32(0,true);};
const sha=x=>createHash('sha256').update(x).digest('hex');
const T=1e-9, A=1e-10, codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const known=new Map(JSON.parse(fs.readFileSync(witness)).rows.filter(r=>r.observed.length===1).map(r=>[r.file,r]));
const wanted=new Map(),miss=[];
for(const r of JSON.parse(fs.readFileSync(source)).rows){
 const w=known.get(r.file);
 if(!w){miss.push(r.file);continue;}
 if(r.owner!==w.owner||r.stream!==w.stream||r.reverse!==w.reverse)throw Error('cap witness scope mismatch');
 const N=G.unit(r.normal),s=(r.reverse?-1:1)*r.depth;
 const E=r.lines.map(([at,key,forward,a,b])=>{
  const v=[a,b,G.add(b,G.mul(N,s)),G.add(a,G.mul(N,s))];
  const order=forward===(s>0)?v:[v[1],v[0],v[3],v[2]];
  return {at,key,order};
 });
 const r0={file:r.file,code:r.code,stream:r.stream,owner:r.owner,reversed:r.reverse};
 wanted.set(r.file,{r0,N,E,stage:w.observed[0].stage,body:w.observed[0].body,checked:null});
}
const sizes=(A,B)=>{
 const f=(k,rev)=>Math.max(...A.map((v,j)=>G.dist(v,B[(k+(rev?-j:j)+4)%4])));
 return {
  unordered:Math.min(...[0,1,2,3].flatMap(j=>[f(j,false),f(j,true)])),
  directed:f(0,false),winding:Math.min(...[0,1,2,3].map(j=>f(j,false)))};
};
const findLoop=(N,F)=>{
 const l=N.get(F.values.loop);
 if(!l||l.values.next)return null;
 const start=l.values.fin,q=[],visited=new Set();
 let pos=start;
 for(let i=0;i<4;i++){
  if(visited.has(pos))return null;
  visited.add(pos);
  const fin=N.get(pos),e=N.get(fin?.values.edge),cur=N.get(e?.values.curve);
  const x=N.get(N.get(N.get(fin?.values.other)?.values.vertex)?.values.point)?.values.pvec;
  const y=N.get(N.get(fin?.values.vertex)?.values.point)?.values.pvec;
  if(cur?.name!=='LINE'||!x||!y)return null;
  q.push([x,y]);pos=fin.values.forward;
 }
 if(pos!==start||q.some((a,i)=>G.dist(a[1],q[(i+1)%4][0])>T))return null;
 return q.map(a=>a[0]);
};
function read(nodes,Z,stage){
 if(stage[0]!==Z.stage[0]||stage[1]!==Z.stage[1])return;
 if(Z.checked)throw Error('duplicate cap state');
 const N=new Map(nodes.map(n=>[n.index,n])),f=[];
 const Q=Z.E;
 for(const n of N.values()){
  if(n.type!==14)continue;
  const S=N.get(n.values.surface);
  const body=N.get(n.values.shell||n.values.front_shell)?.values.body;
  if(body!==Z.body||S?.name!=='PLANE'||Math.abs(G.dot(G.unit(S.values.normal),Z.N))>A)continue;
  const loop=findLoop(N,n);
  if(loop)f.push({face:n.values.node_id??n.index,loop});
 }
 const checks=[];
 for(const r of Q){
  const candidates=f.map(({face,loop})=>({face,...sizes(r.order,loop),
   exactF32:r.order.every((x,j)=>x.every((v,k)=>f32(v)===f32(loop[j][k])))}))
   .sort((a,b)=>a.unordered-b.unordered);
  const exact=candidates.filter(q=>q.unordered<=T);
  checks.push({at:r.at,key:r.key,best:candidates[0]??null,
               exact:exact.map(v=>v.face),sameWinding:exact.filter(v=>v.winding<=T).map(v=>v.face),
               sameOrder:exact.filter(v=>v.directed<=T).map(v=>v.face),
               sameBits:exact.filter(v=>v.exactF32).map(v=>v.face)});
 }
 Z.checked={stage,body:Z.body,eligible:f.length,checks};
}
const results=[];
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,rel)),h=sha(b),Z=wanted.get(h);
 if(!Z)continue;
 wanted.delete(h);
 const Dir=P.streams(b,codec),ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
 const name=ix.streams.find(s=>s.id===Z.r0.stream).name;
 const raw=Dir[name.replace(/-ResolvedFeatures$/,'-Partition')]??Dir[name.replace(/Config-0-ResolvedFeatures$/,'Partition')];
 const sections=P.sections(raw,0,codec).out,j=Z.stage[0],entry=sections[j];
 if(entry?.kind!=='partition')throw Error('native section not available');
 const bytes=Buffer.from(entry.body),parsed=XT.parse(bytes,true);
 if(parsed.error)throw Error('native state parse failed');
 if(Z.stage[1]===null)read(parsed.nodes,Z,[j,null]);
 else if(sections[j+1]?.kind==='deltas')
  delta(Buffer.from(sections[j+1].body),{bytes,parsed},XT,(g,live)=>read([...live.values()],Z,[j,g.id]));
 if(!Z.checked)throw Error('cap witness could not replay');
 results.push({...Z.r0,...Z.checked});
}
if(wanted.size)throw Error('fixture missing');
console.log(JSON.stringify({rows:results.sort((a,b)=>a.file.localeCompare(b.file)),noNativeCapWitness:miss},null,1));
