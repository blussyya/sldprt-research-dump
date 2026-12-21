'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),zlib=require('node:zlib'),{createHash}=require('node:crypto');
const [R,S,ROOT,IN]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const P=require(R+'/src/parasolid/partition'),XT=require(R+'/src/parasolid/xt');
const {topology}=require(R+'/src/parasolid/topology');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const hash=b=>createHash('sha256').update(b).digest('hex');
const Q=JSON.parse(fs.readFileSync(IN)).rows;
const bends=new Map(JSON.parse(fs.readFileSync(S+'/EXP787/verified-legacy-bends.json')).rows.map(x=>[x.stream,x.rows]));
assert.equal(new Set(Q.map(x=>x.h)).size,1);
const H=Q[0].h,out=[];
const same=(a,b)=>a.length===b.length&&a.every((x,j)=>Object.is(x,b[j]));
const tup=(b,a,n)=>Array.from({length:n},(_,j)=>b.readDoubleLE(a+8*j));
const sub=(a,b)=>a.map((v,j)=>v-b[j]);
const dot=(a,b)=>a.reduce((v,x,j)=>v+x*b[j],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const angle=(a,b)=>Math.atan2(Math.hypot(...cross(a,b)),dot(a,b));
const valid=t=>t.every(Number.isFinite);
function cylinders(V,live){
 const N=new Map(live.map(n=>[n.index,n])),bodyId=new Map(),bodyMod=new Map();
 for(const n of live)if(n.type===81){
   const def=N.get(n.values.definition),d=N.get(def?.values.identifier),o=N.get(n.values.owner);
   if(def?.type!==80||d?.type!==79||o?.type!==12)continue;
   const value=n.values.fields.flatMap(k=>N.get(k)?.type===82?Array.from(N.get(k).values.values):[]);
   if(value.length!==1)continue;
   if(d.values.string==='ATOM_ID_2001')bodyId.set(o.index,value[0]);
   if(d.values.string==='LAST_BODY_MODIFYING_FEATURE_ID')bodyMod.set(o.index,value[0]);
 }
 const [body,...extra]=live.filter(n=>n.type===12&&n.values.body_type===1&&bodyId.get(n.index)===101&&bodyMod.get(n.index)===80);
 assert(body&&!extra.length);
 const graph=topology({...V,nodes:live});assert(!graph.errors.length);
 const rings=new Map(graph.rings.map(x=>[x.loop,x.fins]));
 const found=[];
 for(const f of live)if(f.type===14){
   const owner=N.get(f.values.shell)?.values.body??N.get(f.values.front_shell)?.values.body;
   const c=N.get(f.values.surface);
   if(owner!==body.index||c?.type!==51)continue;
   const center=c.values.pvec,axis=c.values.axis,r=c.values.radius;
   const seq=[];
   for(let p=f.values.loop;p;p=N.get(p).values.next){
      const ids=rings.get(p);
      assert(ids?.length);
      for(const q of ids){
       const fin=N.get(q),v=N.get(fin.values.vertex),point=N.get(v?.values.point);
       assert(v?.type===18&&point?.type===29);
       const d=sub(point.values.pvec,center),t=dot(d,axis)/dot(axis,axis);
       seq.push(d.map((x,j)=>x-t*axis[j]));
      }
   }
   assert(seq.length===4&&seq.every(v=>Math.abs(Math.hypot(...v)-r)<=1e-9));
   const span=Math.max(...seq.flatMap(u=>seq.map(v=>angle(u,v))));
   found.push({face:f.values.node_id??f.index,r,center,span,body:body.index});
 }
 assert.equal(found.length,6);
 return found;
}
let seen=false;
for(const rel of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ROOT,rel)),h=hash(raw);
 if(h!==H||seen)continue;
 seen=true;
 const ole=Z.isOLE2(raw)?O.read(raw):null,e=ole?ole.entries.filter(n=>n.type===2):Z.readDirectory(raw);
 const safe=/^(?:(?:Contents\/)?Config-\d+-(?:ResolvedFeatures|Partition))$/i;
 function read(n){
   assert(n&&safe.test(n.name));
   if(ole)return Buffer.from(ole.stream(n));
   const b=zlib.inflateRawSync(raw.subarray(n.dataStart,n.dataStart+n.compSize),{maxOutputLength:Math.max(1,n.size)});
   assert.equal(b.length,n.size);assert.equal(Z.crc32(b),n.crc);return b;
 }
 for(const i of new Set(Q.map(x=>x.i))){
   const name=e[i].name,b=read(e[i]),digest=hash(b),rows=Q.filter(x=>x.i===i);
   const cfg=+(/Config-(\d+)-ResolvedFeatures/i.exec(name)[1]);assert(name===rows[0].n&&rows.every(x=>x.dg===digest));
   const p=read(e.find(q=>q.name===name.replace(/-ResolvedFeatures$/i,'-Partition')));
   const P0=P.sections(p,0,{inflate:zlib.inflateSync,inflateRaw:zlib.inflateRawSync});assert(!P0.error);
   const states=new Map();
   const wanted=new Set(bends.get(i).map(x=>x[9]));
   for(const [j,n] of P0.out.entries()){
    if(n.kind!=='partition')continue;
    const raw=Buffer.from(n.body),V=XT.parse(raw,true);assert(!V.error&&V.terminated&&V.total===V.consumed);
    if(P0.out[j+1]?.kind!=='deltas')continue;
    const result=delta(Buffer.from(P0.out[j+1].body),{bytes:raw,parsed:V},XT,(g,M)=>{
     if(!g.header[4]&&wanted.has(g.id)){
      assert(!states.has(g.id));states.set(g.id,cylinders(V,[...M.values()]));
     }
    });
    assert(!result.error&&!Object.keys(result.mismatch??{}).length);
   }
   assert.equal(states.size,wanted.size);
   for(const q of rows){
    if(!q.scopedOwner.length){out.push({...q,cfg,reason:'outsideTypedBend'});continue;}
    assert.equal(q.scopedOwner.length,1);
    const feature=q.scopedOwner[0],bend=bends.get(i).find(x=>x[0]===feature);
    const center=tup(b,bend[6],3),a=b.readDoubleLE(bend[5]),faces=states.get(bend[9]);
    const C=faces.filter(x=>same(center,x.center));assert.equal(C.length,2);assert(C[0].r!==C[1].r);
    const outer=C.reduce((x,y)=>x.r>y.r?x:y),inner=C.find(x=>x!==outer);
    const read=(d=0)=>tup(b,q.a+9+d,10);
    function errors(v){
     if(!valid(v))return null;
     return [Math.abs(angle(v.slice(0,3),v.slice(3,6))-a),
       Math.abs(Math.hypot(...v.slice(6,8))-outer.r),Math.abs(Math.hypot(...v.slice(8,10))-outer.r)];
    }
    const residual=errors(read()), shifts=[-4,-2,2,4].map(d=>errors(read(d))?.every(x=>x<=1e-9)??false);
    const wrongRadiusFits=[6,8].map(k=>Math.abs(Math.hypot(...read().slice(k,k+2))-inner.r)<=1e-9);
    const wrongAngleFits=faces.some(x=>!C.includes(x)&&Math.abs(angle(read().slice(0,3),read().slice(3,6))-x.span)<=1e-9);
    const nativeAngles=C.map(x=>Math.abs(x.span-a));
    assert(residual.every(x=>x<=1e-9)&&nativeAngles.every(x=>x<=1e-9)&&!shifts.some(Boolean)&&!wrongRadiusFits.some(Boolean)&&!wrongAngleFits);
    out.push({...q,cfg,feature,stage:bend[9],bodyAtom:101,bodyModifier:80,outerFace:outer.face,innerFace:inner.face,
      witnesses:{residual,nativeAngles,shifts,wrongRadiusFits,wrongAngleFits}});
   }
 }
}
assert(seen);
console.log(JSON.stringify(out.sort((a,b)=>a.i-b.i||a.a-b.a)));
