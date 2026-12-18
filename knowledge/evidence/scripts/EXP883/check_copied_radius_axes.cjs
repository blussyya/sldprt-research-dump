'use strict';

const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const q=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_sheet_dimension_copies.py'),root,maps],
                                {env:{...process.env,NATIVE:'1'}}));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');
const G=require(reader+'/src/geom/eval'),{delta}=require('../EXP659/delta_with_forks.cjs');
const {dot,sub,mul,add,norm,dist}=G,T=1e-9,rows=[];
const selected=['final',649,650,657];
const {point,matrix,translation}=q.geometry,axis=matrix.map(v=>v[2]);
const r=q.rows[0].radius,t=.0012192;
const plane=P=>add([0,1,2].map(i=>dot(matrix.map(v=>v[i]),P)),translation);
const axisDist=(P,f)=>{
 const v=sub(P,f.surface.p),A=f.surface.a;
 return norm(sub(v,mul(A,dot(v,A))));
};

function measure(X,id){
 assert.deepEqual(topology(X).errors,[]);
 const N=new Map(X.nodes.map(n=>[n.index,n])),M=build(X),owners=new Map();
 for(const n of X.nodes.filter(n=>n.type===81)){
  const name=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(name))continue;
  const A=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(A.length!==1)continue;
  if(!owners.has(n.values.owner))owners.set(n.values.owner,{});
  owners.get(n.values.owner)[name]=A[0];
 }
 const match=M.faces.filter(f=>f.surface.type==='cylinder'&&
             Math.abs(Math.abs(dot(axis,f.surface.a))-1)<1e-12);
 const pair=match.filter(f=>axisDist(point,f)<T).sort((a,b)=>a.surface.r-b.surface.r);
 assert.equal(pair.length,2);
 assert(pair.every((f,j)=>Math.abs(f.surface.r-[r,r+t][j])<T));
 assert.deepEqual(pair.map(f=>f.id),[127,135]);
 const other=match.filter(f=>Math.min(Math.abs(f.surface.r-r),Math.abs(f.surface.r-r-t))<T&&!pair.includes(f));
 assert(other.every(f=>axisDist(point,f)>T));
 const displaced=add(point,[0,1e-6,0]);
 assert(pair.every(f=>axisDist(displaced,f)>T));
 const body=pair[0].body,meta=owners.get(body);
 assert(pair[1].body===body&&meta.ATOM_ID_2001);
 assert(!q.rows.some(s=>s.owner===meta.LAST_BODY_MODIFYING_FEATURE_ID));
 assert(!M.faces.some(f=>f.body===body&&f.displayId===21));
 assert(![...M.edges.values()].some(e=>e.displayId===21));
 assert(norm(plane(point))<1e-15);
 rows.push({state:id,body,atom:meta.ATOM_ID_2001,owner:meta.LAST_BODY_MODIFYING_FEATURE_ID,
            pair:pair.map(f=>({face:f.id,radius:f.surface.r,axisError:axisDist(point,f),
                              shiftedAxisError:axisDist(displaced,f),normalAlignment:dist(axis,f.surface.a)})),
            otherBend:other.map(f=>[f.id,axisDist(point,f)])});
}
for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name));
 if(createHash('sha256').update(raw).digest('hex')!==q.file)continue;
 const S=P.sections(P.streams(raw)['Contents/Config-0-Partition'],0).out;
 assert(S[0].kind==='partition'&&S[1].kind==='deltas');
 const bytes=Buffer.from(S[0].body),parsed=XT.parse(bytes,true);
 assert(!parsed.error);
 measure(parsed,'final');
 const d=delta(Buffer.from(S[1].body),{bytes,parsed},XT,(g,L)=>{
  if(selected.includes(g.id))measure({...parsed,nodes:[...L.values()]},g.id);
 });
 assert(!d.error&&!Object.keys(d.mismatch??{}).length,d.error);
 break;
}
assert.deepEqual(rows.map(r=>r.state),selected);
const {geometry,...archive}=q;
console.log(JSON.stringify({archive,native:rows},null,2));
