'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(k=>p.resolve(k));
const A=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_modern_thickness.py'),root,maps]));
const P=require(p.join(reader,'src/parasolid/partition')),X=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const G=require(p.join(reader,'src/geom/eval')),{delta}=require('../EXP659/delta_with_forks.cjs');
const raw=new Map(),hashes=new Set(A.map(q=>q.file)),T=1e-9;
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 if(!fs.existsSync(dir))continue;
 for(const path of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(path))continue;
  const data=fs.readFileSync(p.join(dir,path)),hash=createHash('sha256').update(data).digest('hex');
  if(hashes.has(hash))raw.set(hash,data);
 }
}
const out=[];
for(const a of A){
 const R=raw.get(a.file);assert(R);
 const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,a.file+'.json.gz'))));
 const data=P.streams(R),native=ix.streams[a.stream].name.replace(/-ResolvedFeatures$/,'-Partition');
 const parts=P.sections(data[native],0).out,rows=[];
 function verify(x,id){
  assert.deepEqual(topology(x).errors,[]);
  const M=build(x),F=new Map(M.faces.map(q=>[q.id,q]));
  const ids=a.version===18000?[509,751]:F.has(280)?[280,289]:[137,141];
  const f=ids.map(i=>F.get(i));
  assert(f.every(q=>q?.surface.type==='plane')&&f[0].body===f[1].body);
  const [s,t]=f.map(q=>q.surface);
  assert(Math.abs(Math.abs(G.dot(s.n,t.n))-1)<1e-12);
  const planeDistance=Math.abs(G.dot(G.sub(s.p,t.p),s.n)),err=Math.abs(planeDistance-a.thickness);
  assert(err<T&&Math.abs(planeDistance-(a.thickness+1e-6))>T);
  const cyl=[];
  if(a.version===12000){
   const bends=M.faces.filter(v=>v.body===f[0].body&&v.surface.type==='cylinder'&&Math.abs(v.surface.r-.001905)<T);
   assert.equal(bends.length,id===657?1:2);
   for(const inner of bends){
    const i=inner.id,S=inner.surface;
    const candidates=M.faces.filter(v=>v.id!==i&&v.body===inner.body&&v.surface.type==='cylinder'&&
     Math.abs(Math.abs(G.dot(S.a,v.surface.a))-1)<1e-12&&G.norm(G.cross(S.a,G.sub(S.p,v.surface.p)))<T&&
     v.sameSense!==inner.sameSense);
    const others=candidates.filter(v=>v.surface.r>S.r);
    assert.equal(others.length,1);
    const [o]=others,dist=o.surface.r-S.r,error=Math.abs(dist-a.thickness);
    assert(error<T&&Math.abs(dist-(a.thickness+1e-6))>T);
    cyl.push({inner:i,outer:o.id,r0:S.r,r1:o.surface.r,radialDistance:dist,error});
   }
  }
  rows.push({id,planes:ids,planeDistance,planeError:err,cylinders:cyl});
 }
 for(const [i,s] of parts.entries()){
  if(s.kind!=='partition')continue;
  const bytes=Buffer.from(s.body),x=X.parse(bytes,true);assert(!x.error);
  if(i===0)verify(x,'final:0');
  if(a.version===18000||parts[i+1]?.kind!=='deltas')continue;
  const q=delta(Buffer.from(parts[i+1].body),{bytes,parsed:x},X,(g,live)=>{
   if([649,650,657].includes(g.id))verify({...x,nodes:[...live.values()]},g.id);
  });
  assert(!q.error&&!Object.keys(q.mismatch??{}).length,JSON.stringify({error:q.error,mismatch:q.mismatch}));
 }
 assert.equal(rows.length,a.version===18000?1:4);
 out.push({archive:a,native:rows});
}
console.log(JSON.stringify(out));
