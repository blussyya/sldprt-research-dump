'use strict';

// EXP-856. Read the guide wires directly from the Helix feature and compare the consuming sweep.

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(k=>p.resolve(k));
const initial=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'../EXP853/read_helix_start_frames.py'),root,maps,'--native']));
const screw=JSON.parse(fs.readFileSync(p.join(__dirname,'../EXP851/checked-archive.json'),'utf8'));
const coupler=JSON.parse(fs.readFileSync(p.join(__dirname,'../EXP851/checked-variants.json'),'utf8'));
const P=require(p.join(reader,'src/parasolid/partition')),X=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const G=require(p.join(reader,'src/geom/eval')),{delta}=require('../EXP659/delta_with_forks.cjs');
const {dist,add,sub,dot,cross,mul,unit,norm}=G,TAU=2*Math.PI;
const cfg={d799e9a3:{stream:7,guide:[[698,55778,64399,68891]],profile:71999,copy:73387,native:7726},
           '0d68d32d':{stream:9,guide:[[382,40656,46194,51474],[910,104988,106631,112287]]}};
const exact=(a,b)=>a.length===b.length&&a.every((x,i)=>Object.is(x,b[i]));
const result=[],fields=[];
function body(buffer,start){
 const x=P.sections(buffer,start).out[0];
 assert.equal(x.kind,'plain');
 const q=X.parse(x.body,true);
 assert(!q.error);
 assert.deepEqual(topology(q).errors,[]);
 return {model:build(q),nodes:q.nodes,packedSha:createHash('sha256').update(x.body).digest('hex')};
}
function wire(v){
 const m=v.model;
 assert.equal(m.faces.length,0);assert.equal(m.edges.size,1);assert.equal(m.vertices.size,2);
 const [e]=m.edges.values();assert.equal(e.curve.type,'bspline');assert.equal(e.curve.degree,3);
 assert.equal(e.curve.weights,null);
 return e;
}
function stamps(body,owner){
 const N=new Map(body.nodes.map(n=>[n.index,n]));
 const W=body.nodes.filter(n=>n.type===81&&N.get(n.values.owner)?.type===16)
   .flatMap(n=>n.values.fields.filter(f=>N.get(f)?.type===82).map(f=>Array.from(N.get(f).values.values)));
 const T=W.filter(j=>j.length===5&&j[0]===35&&j[1]===owner&&j[3]===0&&j[4]===1);
 assert.equal(T.length,1);
 return T[0][2];
}
function measure(c,Q,H,P,N,mode){
 const n=mode===1?1:-1;
 const r0=sub(Q.start,Q.centre),r=norm(r0),U=unit(r0),V=cross(Q.normal,U);
 const [lo,hi]=G.curveRange(c),samples=8193,rows=[];
 let cycle=0,prev=null;
 for(let j=0;j<samples;j++){
  const p=G.curvePoint(c,lo+(hi-lo)*j/(samples-1)),v=sub(p,Q.centre),z=dot(v,Q.normal);
  const theta=Math.atan2(dot(v,V),dot(v,U));
  if(prev!==null&&theta-prev>Math.PI)cycle--;
  if(prev!==null&&theta-prev<-Math.PI)cycle++;
  prev=theta;
  rows.push([theta+cycle*TAU,z,norm(sub(v,mul(Q.normal,z)))]);
 }
 const [a,b]=[rows[0],rows.at(-1)],turn=(b[0]-a[0])/TAU,height=b[1]-a[1];
 assert(turn<0&&Math.abs(turn+N)<1e-8);
 assert(Math.abs(height-n*H)<1e-15);
 const pitch=Math.abs(height/turn);assert(Math.abs(pitch-P)<1e-14);
 const picked=G.curvePoint(c,lo),start=dist(picked,Q.start);assert(start<1e-15);
 const radial=Math.max(...rows.map(o=>Math.abs(o[2]-r)));
 const ideal=Math.max(...rows.map(o=>Math.abs(o[1]-a[1]+n*(o[0]-a[0])*P/TAU)));
 const wrong=Math.abs(height+n*H);assert(wrong>.01);
 assert(radial<1e-5&&ideal<1e-5,JSON.stringify({radial,ideal,controlCount:c.ctrl.length}));
 return {controlCount:c.ctrl.length,knots:c.knots.length,radius:r,samples,signedTurns:turn,signedHeight:height,
         pitch,startError:start,radialError:radial,idealAxialError:ideal,wrongDirectionEndError:wrong};
}
function sourceFrame(b,at,Q){
 const pts=Array.from({length:3},(_,j)=>Array.from({length:3},(_,i)=>b.readDoubleLE(at+31+24*j+8*i)));
 const [zero,start,centre]=pts;
 if(Q){
  assert(exact(start,Q.start)&&exact(centre,Q.centre));
  return {start,centre,normal:mul(Q.axis,-1)};
 }
 const U=sub(zero,centre),V=sub(start,centre),normal=unit(cross(U,V)),theta=b.readDoubleLE(at);
 assert(Math.abs(theta-Math.PI/2)<1e-12);
 assert(dist(add(add(centre,mul(U,Math.cos(theta))),mul(cross(normal,U),Math.sin(theta))),start)<1e-16);
 return {start,centre,normal};
}
function mainState(buffer){
 const raw=P.sections(buffer,0).out;
 let snapshot;
 for(const [j,s] of raw.entries()){
  if(s.kind!=='partition'||raw[j+1]?.kind!=='deltas')continue;
  const bytes=Buffer.from(s.body),parsed=X.parse(bytes,true);
  assert(!parsed.error);
  const out=delta(Buffer.from(raw[j+1].body),{bytes,parsed},X,(g,live)=>{
   if(g.id===7726)snapshot=build({...parsed,nodes:[...live.values()]});
  });
  assert(!out.error&&!Object.keys(out.mismatch??{}).length);
 }
 assert(snapshot);
 return snapshot;
}
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const f of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(dir,f)),h=createHash('sha256').update(raw).digest('hex'),d=h.slice(0,8),C=cfg[d];
  if(!C)continue;
  const index=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),A=P.streams(raw);
  const name=index.streams[C.stream].name,b=Buffer.from(A[name]),out=[];
  let first;
  for(const [owner,start,params,D7] of C.guide){
   const Q=initial.find(q=>q.file===h&&q.offset===D7),r=body(b,start),e=wire(r),m=b.readUInt32LE(params+8);
   assert((owner===910?1:0)===m);
   const [H,P,N]=[16,24,32].map(k=>b.readDoubleLE(params+k));
   const old=owner===698?{height:screw.archive[1],pitch:screw.archive[2],turns:screw.archive[3]}:coupler.helices.find(x=>x.owner===owner);
   assert(exact([H,P,N],[old.height,old.pitch,old.turns]));
   const V=sourceFrame(b,D7,Q);
   const measurement=measure(e.curve,V,H,P,N,m);
   out.push({owner,start,edge:e.id,stamp:stamps(r,owner),mode:m,...measurement});
   fields.push([d,C.stream,params+8,params+12,'helixWire.axialDirectionSelector']);
   if(owner===910){
    fields.push([d,C.stream,D7+31,D7+55,'helixWire.secondZeroAnglePoint'],
                [d,C.stream,D7+55,D7+79,'helixWire.secondRotatedStartPoint'],
                [d,C.stream,D7+79,D7+103,'helixWire.secondCircleCentre']);
   }
   first??=r;
  }
  const row={file:h,save:index.version,guides:out};
  if(C.copy){
   const u=body(b,C.copy),v=wire(u),w=wire(first);
   assert.notEqual(first.packedSha,u.packedSha);
   assert.deepEqual(v.curve,w.curve);
   assert.deepEqual(v.v.map(i=>u.model.vertices.get(i).p),w.v.map(i=>first.model.vertices.get(i).p));
   const q=body(b,C.profile).model;
   assert.equal(q.faces.length,1);assert.equal(q.edges.size,4);assert.equal(q.vertices.size,4);
   assert([...q.edges.values()].every(v=>v.curve.type==='line'));
   const N=mainState(A[name.replace(/-ResolvedFeatures$/,'-Partition')]),found=[];
   for(const [j,e] of N.edges)if(e.curve.type==='bspline'){
    const matches=[...q.vertices].filter(([,v])=>exact(v.p,e.curve.ctrl[0]));
    assert.equal(matches.length,1);
    found.push([j,matches[0][0],e.curve.ctrl.length]);
   }
   assert.equal(found.length,2);
   row.consumingCopy={start:C.copy,controls:v.curve.ctrl.length,knots:v.curve.knots.length,
                      profile:C.profile,profileRootStarts:found};
  }
  result.push(row);
 }
}
assert.equal(result.length,2);
console.log(JSON.stringify({result:result.sort((a,b)=>a.file.localeCompare(b.file)),fields:fields.sort((a,b)=>a[0].localeCompare(b[0])||a[2]-b[2])}));
