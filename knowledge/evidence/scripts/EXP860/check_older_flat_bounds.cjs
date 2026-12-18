'use strict';

// EXP-860. Check which old flat-box bounds can be reproduced from native history.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(k=>p.resolve(k));
const archive=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'../EXP859/read_flat_box_rectangles.py'),root,maps]));
const P=require(p.join(reader,'src/parasolid/partition')),X=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const {edgePath}=require(p.join(reader,'src/brep/volume')),G=require(p.join(reader,'src/geom/eval'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const {sub,dot,dist}=G,T=1e-9;
const factor=Number(process.env.FLAT_FACTOR??0.5);
assert(factor>=0&&factor<=1);
const cases={'636b653d':{keep:['final:0',649,650,657]},'86514282':{keep:['final:0',16021,16022,16112]}};
const raw=new Map();
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const file of fs.readdirSync(dir,{recursive:true})){
  if(!/\.sldprt$/i.test(file)||file.includes('not-a-part'))continue;
  const b=fs.readFileSync(p.join(dir,file)),hash=createHash('sha256').update(b).digest('hex');
  if(cases[hash.slice(0,8)])raw.set(hash,b);
 }
}
function chain(M){
 const E=[76,80,85].map(i=>M.edges.get(i));assert.deepEqual(E.map(e=>e.curve.type),['line','circle','line']);
 const [right,bend,horizontal]=E;
 const v=bend.v.find(k=>horizontal.v.includes(k)),u=bend.v.find(k=>right.v.includes(k));
 assert(v!==undefined&&u!==undefined&&v!==u);
 const flatOrigin=M.vertices.get(v).p;
 const pipe=edgePath(bend,M.vertices),theta=Math.abs(pipe.t1-pipe.t0);
 const R=pipe.c.r;
 const faces=M.faces.some(f=>f.id===280)?[280,289]:[137,141];
 const [A,B]=faces.map(i=>M.faces.find(f=>f.id===i).surface);
 assert(Math.abs(dot(A.n,B.n))>1-1e-12);
 const thickness=Math.abs(dot(sub(A.p,B.p),A.n));
 assert(Math.abs(thickness-.0012192)<1e-15&&Math.abs(theta-Math.PI/2)<1e-12);
 const line=e=>dist(...e.v.map(k=>M.vertices.get(k).p));
 let lower=horizontal.v.find(k=>k!==v);
 const otherOrigin=M.vertices.get(lower).p;
 let lengthOther=0;
 const other=M.edges.get(401),left=M.edges.get(484);
 if(other&&left){
  assert(other.v.includes(lower)&&other.v.some(k=>left.v.includes(k)));
  const j=edgePath(other,M.vertices),delta=Math.abs(j.t1-j.t0);
  assert(Math.abs(delta-theta)<1e-12&&Math.abs(j.c.r+thickness-R)<1e-15);
  lengthOther=line(left)+(j.c.r+thickness/2)*delta;
 }
 const developed=line(right)+(R-thickness/2)*theta;
 return {flatOrigin,otherOrigin,developed,lengthOther,radius:R,theta,thickness};
}
function unfoldTray(M,rows){
 const faces=M.faces.filter(f=>f.body===2),p0=faces.find(f=>f.id===485),p1=faces.find(f=>f.id===491);
 assert(p0&&p1&&p0.surface.type==='plane'&&p1.surface.type==='plane');
 const thickness=Math.abs(dot(sub(p0.surface.p,p1.surface.p),p0.surface.n));
 assert(Math.abs(thickness-.001)<1e-15);
 const edgeSet=f=>new Set(f.loops.flatMap(l=>l.coedges.map(q=>q.edge)));
 const F=faces.filter(f=>f.surface.type==='cylinder'&&f.surface.r>.0025&&f.surface.r<.0035&&
  Math.abs(f.surface.p[2]+f.surface.r)<1e-12&&Math.abs(f.surface.a[2])<1e-12);
 assert.equal(F.length,4);
 const sides=[];
 for(const f of F){
  const c=f.surface,J=edgeSet(f),k=Math.abs(c.a[0])>1-1e-12?1:0;
  assert(Math.abs(c.a[1-k])>1-1e-12);
  const dir=Math.sign(c.p[k]);
  assert(dir===1||dir===-1);
  const neighbors=faces.filter(g=>g.id!==f.id&&g.surface.type==='plane'&&[...edgeSet(g)].some(e=>J.has(e)));
  const [lower]=neighbors.filter(g=>Math.abs(g.surface.n[k])>1-1e-12&&
    Math.abs(g.surface.p[k]-c.p[k]-dir*c.r)<T);
  assert(lower&&neighbors.includes(p0));
  const theta=Math.acos(Math.abs(dot(lower.surface.n,p0.surface.n)));
  assert(Math.abs(theta-Math.PI/2)<1e-12);
  const ids=[...edgeSet(lower)].flatMap(e=>M.edges.get(e)?.v??[]);
  const end=Math.min(...ids.map(i=>M.vertices.get(i).p[2]));
  const vertical=c.p[2]-end;
  assert(Math.abs(vertical-.0171)<T);
  const flat=c.p[k]+dir*(vertical+(c.r-thickness*(1-factor))*theta);
  const noCorrection=c.p[k]+dir*(vertical+c.r*theta);
  sides.push({face:f.id,wall:lower.id,axis:k,dir,radius:c.r,theta,vertical,flat,noCorrection});
 }
 const bounds=(axis,word)=>sides.filter(s=>s.axis===axis).sort((a,b)=>a.dir-b.dir).map(s=>s[word]);
 const developed=[0,1].map(k=>bounds(k,'flat'));
 const naive=[0,1].map(k=>bounds(k,'noCorrection'));
 assert(developed.every(d=>d.length===2));
 const score=(A,B)=>Math.max(...A.flat().map((v,j)=>Math.abs(v-B.flat()[j])));
 const older=rows.map(q=>({a:q.a,residual:score(developed,q.extent.slice(0,2)),
                         noCorrection:score(naive,q.extent.slice(0,2))}));
 if(factor===0.5)assert(older[0].residual>.26&&older.slice(1).every(m=>m.residual<T&&m.noCorrection>7e-4));
 return {thickness,faces:sides.map(({flat,noCorrection,...x})=>x),boxes:older};
}
function dimensions(M,rows,mode){
 const V=[...M.vertices.values()].map(x=>x.p);
 assert(V.length>0);
 if(mode==='86514282'){
  const sides=[0,1].map(j=>Math.max(...V.map(x=>x[j]))-Math.min(...V.map(x=>x[j]))).sort((a,b)=>a-b);
  return rows.map(q=>{
   const shape=[...q.shape].sort((a,b)=>a-b);
   const spanDifference=Math.max(...sides.map((s,j)=>Math.abs(s-shape[j])));
   assert(spanDifference>1e-2);
   return {a:q.a,spanDifference,sides};
  });
 }
 const S=chain(M);
 return rows.map(q=>{
  const u=q.matrix.slice(0,3),v=q.matrix.slice(3,6);
  const X=V.map(a=>dot(u,a)+q.base[0]),Y=V.map(a=>dot(v,a)+q.base[1]);
  const left=dot(v,S.otherOrigin)+q.base[1]-S.lengthOther;
  const right=dot(v,S.flatOrigin)+q.base[1]+S.developed;
  const maxRightError=Math.max(Math.abs(right-q.extent[1][1]),Math.abs(Math.max(...X)-q.extent[0][1]),
    Math.abs(Math.min(...X)-q.extent[0][0]));
  const wrongProjection=Math.abs(Math.max(...Y)-q.extent[1][1]);
  const wrongBendRadius=Math.abs(right+(S.theta*S.thickness/2)-q.extent[1][1]);
  assert(maxRightError<T&&wrongProjection>.012&&wrongBendRadius>.0009);
  const leftError=Math.abs(left-q.extent[1][0]);
  assert(leftError>1e-3);
  return {a:q.a,maxRightError,leftError,wrongProjection,wrongBendRadius,radius:S.radius,thickness:S.thickness};
 });
}
const output=[];
for(const row of archive.rows.filter(q=>cases[q.file.slice(0,8)])){
 const mode=row.file.slice(0,8),check=cases[mode];
 const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,row.file+'.json.gz'))));
 const b=P.streams(raw.get(row.file))[ix.streams[row.stream].name.replace(/-ResolvedFeatures$/,'-Partition')];
 const parts=P.sections(b,0).out,st=[];
 function collect(parsed,id){
  if(!check.keep.includes(id))return;
  assert.deepEqual(topology(parsed).errors,[]);
  const M=build(parsed);
  const trayWanted = id===16022 || (process.env.TRAY_FINAL==='1' && id==='final:0');
  const developed=mode==='86514282'&&trayWanted?unfoldTray(M,row.boxes):undefined;
  st.push({id,box:dimensions(M,row.boxes,mode),developed});
 }
 for(const [j,s] of parts.entries()){
  if(s.kind!=='partition')continue;
  const bytes=Buffer.from(s.body),parsed=X.parse(bytes,true);
  assert(!parsed.error);
  collect(parsed,'final:'+j);
  if(parts[j+1]?.kind!=='deltas')continue;
  const d=delta(Buffer.from(parts[j+1].body),{bytes,parsed},X,(g,live)=>collect({...parsed,nodes:[...live.values()]},g.id));
  assert(!d.error&&!Object.keys(d.mismatch??{}).length);
 }
 assert.deepEqual(st.map(t=>t.id),check.keep);
 output.push({file:row.file,save:row.save,states:st});
}
assert.equal(output.length,2);
console.log(JSON.stringify(output));
