'use strict';

// EXP-859. Develop the three connected native spans with a half-thickness bend correction.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(k=>p.resolve(k));
const A=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_flat_box_rectangles.py'),root,maps]));
const row=A.rows.find(i=>i.file.startsWith('f6facc43')&&i.save===18000);
assert(row&&row.boxes.length===3);
const P=require(p.join(reader,'src/parasolid/partition')),X=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const {edgePath}=require(p.join(reader,'src/brep/volume')),G=require(p.join(reader,'src/geom/eval'));
const {sub,dot,dist}=G;
const T=1e-9;
const factor=Number(process.env.FLAT_FACTOR??0.5);
assert(factor>=0&&factor<=1);
const dir=p.join(root,'test files online');
const file=fs.readdirSync(dir,{recursive:true}).find(k=>p.basename(k).startsWith(row.file.slice(0,8)));
const raw=fs.readFileSync(p.join(dir,file));
assert.equal(createHash('sha256').update(raw).digest('hex'),row.file);
const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,row.file+'.json.gz'))));
const b=P.streams(raw)[ix.streams[row.stream].name.replace(/-ResolvedFeatures$/,'-Partition')];
const partitions=P.sections(b,0).out.filter(x=>x.kind==='partition');
assert.equal(partitions.length,1);
const native=X.parse(partitions[0].body,true);
assert(!native.error);assert.deepEqual(topology(native).errors,[]);
const M=build(native),E=[466,1330,643].map(i=>M.edges.get(i));
assert.deepEqual(E.map(e=>e.curve.type),['line','circle','line']);
const [ends0,arc,ends1]=E.map(e=>e.v);
assert.equal(ends0.filter(v=>arc.includes(v)).length,1);
assert.equal(ends1.filter(v=>arc.includes(v)).length,1);
assert(!ends0.some(v=>ends1.includes(v)));
const near=M.vertices.get(ends0.find(v=>!arc.includes(v))).p;
const far=M.vertices.get(ends1.find(v=>!arc.includes(v))).p;
const L=[0,2].map(i=>dist(...E[i].v.map(k=>M.vertices.get(k).p)));
assert(L.every(x=>x>0));
const a=edgePath(E[1],M.vertices),theta=Math.abs(a.t1-a.t0);
const planes=[509,751].map(i=>M.faces.find(f=>f.body===2&&f.id===i).surface);
assert(planes.every(x=>x.type==='plane')&&Math.abs(dot(planes[0].n,planes[1].n))>1-1e-12);
const thickness=Math.abs(dot(sub(planes[0].p,planes[1].p),planes[0].n));
assert(Math.abs(thickness-.000889)<1e-15);
const chain=L[0]+(a.c.r-thickness*(1-factor))*theta+L[1];
const bare=L[0]+a.c.r*theta+L[1];
const wrong=L[0]+(a.c.r+thickness/2)*theta+L[1];
const checked=[];
for(const q of row.boxes){
 const [u,v]=[q.matrix.slice(0,3),q.matrix.slice(3,6)];
 assert(Math.abs(u[0]+1)<1e-12&&Math.abs(v[2]+1)<1e-12);
 const nearY=dot(v,near)+q.base[1],projection=dot(v,far)+q.base[1];
 const x=[...M.vertices.values()].map(t=>dot(u,t.p)+q.base[0]);
 const ref=[Math.min(...x),Math.max(...x),nearY-chain,nearY];
 const got=[...q.extent[0],...q.extent[1]];
 const err=Math.max(...ref.map((x,j)=>Math.abs(x-got[j])));
 if(factor===0.5)assert(err<T);
 assert(Math.abs(projection-got[2])>2.2e-5&&Math.abs(nearY-bare-got[2])>2.5e-5&&
        Math.abs(nearY-wrong-got[2])>5e-5);
 checked.push({offset:q.a,maxExtentError:err,foldedProjectionError:Math.abs(projection-got[2]),
               withoutThicknessError:Math.abs(nearY-bare-got[2]),oppositeThicknessError:Math.abs(nearY-wrong-got[2])});
}
console.log(JSON.stringify({file:row.file,edges:E.map(e=>e.id),planes:[509,751],thickness,theta,
 radius:a.c.r,developedSpan:chain,straightLengths:L,boxes:checked}));
