'use strict';

// EXP-946. Compare parent flange dimensions with four earlier-to-later native joins.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto'),
 {execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition')),X=require(p.join(reader,'src/parasolid/xt')),
 {build}=require(p.join(reader,'src/brep/native')),G=require(p.join(reader,'src/geom/eval'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const Q0=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'../EXP848/read_edge_flange_frames.py'),
 root,maps,'--native'])).find(q=>q.file.startsWith('86514282'));
const h=Q0.file,T=1e-9;
let raw;
for(const d of ['original','new','online']){
 const root0=p.join(root,'test files '+d);
 for(const file of fs.readdirSync(root0,{recursive:true})){
  if(!/\.sldprt$/i.test(file)||file.split(p.sep).includes('not-a-part'))continue;
  const b=fs.readFileSync(p.join(root0,file));if(createHash('sha256').update(b).digest('hex')===h)raw=b;
 }
}
assert(raw);
const A=P.streams(raw);
const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
const k=ix.streams[9].name,rf=Buffer.from(A[k]),stateIds=[16112,16022];
const n=Buffer.from('moEdgeFlange_c');
const classAt=rf.indexOf(n)-6;
assert.equal(classAt+6+n.length,116575);
const ends=[166973,168647,170143,171880,173546,176482];
const params={};
for(const [i,q]of ends.entries()){
 const label=['D1','D2','D3','D6','D7','D8'][i];
 assert(rf.subarray(q+2,q+10).equals(Buffer.concat([Buffer.from([255,254,255,2]),Buffer.from(label,'utf16le')])));
 params[label]={at:q+32,value:rf.readDoubleLE(q+32)};
}
const r=params.D1.value,H=params.D7.value,t=params.D8.value;
assert(rf.subarray(classAt-24,classAt-16).equals(rf.subarray(params.D7.at,params.D7.at+8)));
const childR=[130477,139494,148405,157316].map(at=>rf.readDoubleLE(at));
assert(childR.every(x=>x===r));
const childT=[135996,144907,153818,162729].map(at=>rf.readDoubleLE(at));
assert(childT.every(x=>x===.00075&&x!==t));
const states=new Map(),s=P.sections(Buffer.from(A[k.replace(/-ResolvedFeatures$/,'-Partition')]),0).out;
for(const [j,q]of s.entries()){
 if(q.kind!=='partition'||s[j+1]?.kind!=='deltas')continue;
 const b=Buffer.from(q.body),parsed=X.parse(b,true);assert(!parsed.error);
 const d=delta(Buffer.from(s[j+1].body),{bytes:b,parsed},X,(g,live)=>{
  if(stateIds.includes(g.id))states.set(g.id,build({...parsed,nodes:[...live.values()]}));
 });
 assert(!d.error&&!Object.keys(d.mismatch??{}).length);
}
assert.equal(states.size,2);
const old=states.get(16112),now=states.get(16022),out=[];
const signed=(p,q,V)=>G.dot(G.sub(p,q),V),R=r+t;
const edgeIds=f=>f.loops.flatMap(l=>l.coedges.map(c=>c.edge));
const points=(f,M)=>[...new Set(edgeIds(f).flatMap(e=>M.edges.get(e).v??[]).filter(Boolean))].map(v=>M.vertices.get(v).p);
const outer=f=>G.mul(f.surface.n,f.sameSense?1:-1);
for(const [i,row]of Q0.rows.entries()){
 const [U,V,l,m,C]=row.xyz;
 const prev=old.faces.filter(f=>f.body===2&&f.surface.type==='plane'&&G.dist(outer(f),G.mul(V,-1))<=1e-12);
 const lower=prev.map(f=>[f.id,-signed(f.surface.p,C,V)]).filter(([,x])=>x>0&&x<.01).sort((a,b)=>a[1]-b[1]);
 const off=G.add(G.sub(C,G.mul(U,R)),G.mul(V,r)),d=G.cross(U,V);
 const cyl=now.faces.filter(f=>f.body===2&&f.surface.type==='cylinder'&&Math.abs(f.surface.r-R)<=T&&
  G.norm(G.cross(f.surface.a,d))<=1e-12&&G.norm(G.cross(G.sub(f.surface.p,off),d))<=T);
 assert.equal(cyl.length,1);
 const [c]=cyl,E=new Set(edgeIds(c)),wall=now.faces.filter(f=>f.body===2&&f.surface.type==='plane'&&G.dist(outer(f),U)<=1e-12&&edgeIds(f).some(e=>E.has(e)));
 assert.equal(wall.length,1);assert(lower.length);
 const positions=wall.flatMap(f=>points(f,now).map(v=>signed(v,C,V)));
 out.push({oldThickness:[lower[0][0],lower[0][1],Math.abs(t-lower[0][1])],outer:c.id,
  wall:wall.map(x=>x.id),lip:Math.max(...positions),root:Math.min(...positions),
  lipErr:Math.abs(Math.max(...positions)-(H-t)),heightNoThickness:Math.abs(Math.max(...positions)-H),
  wrongHeight:Math.abs(Math.max(...positions)-(params.D6.value-t)),outerRadius:c.surface.r,childD8:childT[i]});
}
assert(out.length===4&&out.every(x=>x.oldThickness[2]===0&&x.lipErr===0&&
 x.heightNoThickness>9e-4&&x.wrongHeight>.009&&Math.abs(x.outerRadius-R)<T));
console.log(JSON.stringify({h,source:57,states:stateIds,depthCopy:classAt-24,params,out},null,2));
