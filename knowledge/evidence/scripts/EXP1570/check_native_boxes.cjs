'use strict';
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict'),{createHash}=require('node:crypto');
const [R,S,ROOT,IN]=process.argv.slice(2).map(p=>path.resolve(p));
const O=require(R+'/src/container/ole'), Z=require(R+'/src/container/modern');
const A=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const P=require(R+'/src/parasolid/partition'),XT=require(R+'/src/parasolid/xt'),{build}=require(R+'/src/brep/native');
const G=require(R+'/src/geom/eval'),{delta}=require(S+'/EXP659/delta_with_forks.cjs');
const TAU=2*Math.PI,len=v=>Math.hypot(...v),mod=v=>((v%TAU)+TAU)%TAU;
const base=c=>c?.type==='trimmed'?base(c.basis):c;
function unpack(V,Q){
 const nodes=V.nodes,N=new Map(nodes.map(n=>[n.index,n])),M=build(V), A=new Map(), owners=new Map();
 for(const n of nodes){
  if(n.type!==81)continue;
  const node=N.get(n.values.owner),s=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(s==='LAST_BODY_MODIFYING_FEATURE_ID'&&node?.type===12){
   const w=n.values.fields.flatMap(v=>[...N.get(v)?.values.values??[]]);
   if(w.length===1)A.set(node.index,w[0]);
  }
  if(s==='FACE_ID_2001'&&node?.type===14){
   const d=N.get(n.values.fields[2])?.values.values;
   if(d?.length>=2&&Q.has(d[1]))owners.set(node.values.section_node_id??node.values.node_id??node.index,d[1]);
  }
 }
 const out=[];
 function box(faces,mode,owner,lid){
  const es=new Set(faces.flatMap(f=>f.loops.flatMap(l=>l.coedges.map(c=>c.edge))));
  if(!es.size)return;
  const vs=new Set([...es].flatMap(i=>M.edges.get(i)?.v??[]));
  const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
  function grow(p){if(p&&p.every(Number.isFinite))p.forEach((v,j)=>{lo[j]=Math.min(lo[j],v);hi[j]=Math.max(hi[j],v);});}
  for(const i of vs)grow(M.vertices.get(i)?.p);
  function emit(k){
   const v=G.sub(hi,lo);
   if(v.every(Number.isFinite)&&Math.min(...v)>=0)out.push([mode,k,owner,lid,faces.length,lo.map((x,i)=>(x+hi[i])/2),len(v)]);
  }
  emit('vertices');
  let unknown=0;
  for(const i of es){
   const e=M.edges.get(i),c=base(e?.curve);
   if(c?.type==='line')continue;
   if(c?.type!=='circle'&&c?.type!=='ellipse'){unknown++;continue;}
   const Y=G.unit(G.cross(c.n,c.x)),r1=c.r??c.r1,r2=c.r??c.r2;
   const angle=p=>Math.atan2(G.dot(G.sub(p,c.c),Y)/r2,G.dot(G.sub(p,c.c),c.x)/r1);
   if(e.v?.some(x=>x==null||!M.vertices.has(x))){unknown++;continue;}
   const a=e.v?angle(M.vertices.get(e.v[e.sameSense?0:1]).p):0;
   let w=e.v?mod(angle(M.vertices.get(e.v[e.sameSense?1:0]).p)-a):TAU;
   if(e.v?.[0]===e.v?.[1])w=TAU;
   if(w<1e-12){unknown++;continue;}
   for(let j=0;j<3;j++){
    const t=Math.atan2(r2*Y[j],r1*c.x[j]),m=Math.hypot(r1*c.x[j],r2*Y[j]);
    if(mod(t-a)<=w+1e-12)hi[j]=Math.max(hi[j],c.c[j]+m);
    if(mod(t+Math.PI-a)<=w+1e-12)lo[j]=Math.min(lo[j],c.c[j]-m);
   }
  }
  if(!unknown&&faces.every(f=>['plane','cylinder','cone'].includes(f.surface?.type)))emit('boundedAnalyticEdges');
 }
 for(const bid of new Set(M.faces.map(f=>f.body))){
  const F=M.faces.filter(f=>f.body===bid);
  if(!F.length)continue;
  const mod=A.get(bid)??null;
  box(F,'wholeBody',mod,bid);
  for(const fid of Q){
   const f0=F.filter(f=>owners.get(f.displayId)===fid);
   if(f0.length)box(f0,'featureFaceSubset',fid,bid);
  }
 }
 return out;
}
const wanted=JSON.parse(fs.readFileSync(IN)).rows;
const parts=new Set(wanted.map(r=>r.h));
const sha=b=>createHash('sha256').update(b).digest('hex');
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const out=[];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)), hash=sha(raw);
    if(!parts.delete(hash))continue;
    const archive=A.archive(raw);
    const ole=Z.isOLE2(raw)?O.read(raw):null;
    const phys=ole?ole.entries.filter(x=>x.type===2):Z.readDirectory(raw);
    const safe=/^(?:(?:Contents\/)?Config-\d+-(?:ResolvedFeatures|Partition)|(?:Contents\/)?Partition)$/i;
    const read=n=>{
        assert(safe.test(n));
        const e=phys.find(e=>e.name===n);
        assert(e);
        const b=ole?Buffer.from(ole.stream(e)):z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:e.size});
        if(!ole){assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);}
        return b;
    };
    for(const row of wanted.filter(r=>r.h===hash)){
        const [x,y]=row.candidates[0];
        const b=read(archive.exact('Config-'+row.scope+'-ResolvedFeatures'));
        assert.equal(sha(b),row.rfSHA256);
        assert(b.subarray(x,x+32).equals(b.subarray(y,y+32)));
        const n=archive.exact('Config-'+row.scope+'-Partition')??(row.scope===0?archive.exact('Partition'):null);
        if(!n){out.push({h:hash,i:row.i,a:row.a,noPartition:true});continue;}
        const chain=P.sections(read(n),0,codec);
        assert(!chain.error);
        const cx=[0,8,16].map(v=>b.readDoubleLE(x+v)), diameter=b.readDoubleLE(x+24);
        const variants=[-4,-2,2,4].map(d=>[d,[0,8,16].map(v=>b.readDoubleLE(x+d+v)),b.readDoubleLE(x+d+24)]);
        const states=[];
        const width=[4,8,12,16,20];
        const maybe=new Set(width.map(w=>b.readUInt32LE(row.a-w-8)).filter(v=>v>0&&v<65536));
        function inspect(parsed,index,step){
            const values=unpack(parsed,maybe);
            const matches=[], shifted=[];
            for(const r of values){
                const e0=len(G.sub(cx,r[5])),e1=Math.abs(diameter-r[6]);
                if(Math.max(e0,e1)<=1e-9)matches.push([...r.slice(0,5),e0,e1,cx.every((n,j)=>Object.is(n,r[5][j]))&&Object.is(diameter,r[6])]);
                for(const [d,c,w]of variants)if(Math.max(len(G.sub(c,r[5])),Math.abs(w-r[6]))<=1e-9)shifted.push(d);
            }
            states.push({index,step,compared:values.length,matches,shifted});
        }
        for(const [j,e]of chain.out.entries()){
            if(e.kind!=='partition')continue;
            const bytes=Buffer.from(e.body),V=XT.parse(bytes,true);
            assert(!V.error&&V.terminated&&V.total===V.consumed);
            inspect(V,j,null);
            if(chain.out[j+1]?.kind!=='deltas')continue;
            const pending=[];
            const replay=delta(Buffer.from(chain.out[j+1].body),{bytes,parsed:V},XT,(g,live)=>pending.push([g.id,[...live.values()]]));
            assert(!replay.error&&!Object.keys(replay.mismatch??{}).length);
            for(const [id,nodes]of pending)inspect({...V,nodes},j,id);
        }
        out.push({h:hash,i:row.i,a:row.a,scope:row.scope,states});
    }
}
assert.equal(parts.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
