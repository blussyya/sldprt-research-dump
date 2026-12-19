'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,measurements]=process.argv.slice(2).map(q=>p.resolve(q));
const scripts=p.resolve(__dirname,'..');
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),
      {build}=require(reader+'/src/brep/native'),G=require(reader+'/src/geom/eval');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const part='afbee158fc56f49a436d36ef0b72db51c336ba3082f70c289186fe1239480ce4';
const proof=JSON.parse(fs.readFileSync(p.join(scripts,'EXP1093/earlier-knot-check.json')));
const d=JSON.parse(fs.readFileSync(measurements)).rows.find(r=>r.file===part&&r.id===140&&r.stream===7);
if(!d)throw Error('missing indexed shell D1');
const rows=proof.filter(x=>x.file===part.slice(0,8)).map(x=>({face:x.face,snapshot:[0,2037],
                   spatial:[{state:[0,2038],source:x.sourceFace}]}));
if(rows.length!==6)throw Error('unexpected predecessor check count');
const W=new Map([[part,[{stream:7,rows,thickness:d.values[0][2]}]]]);
const out=[],rangeOf=G.surfaceRange;
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,rel)),h=createHash('sha256').update(raw).digest('hex');
 if(!W.has(h))continue;
 const Q=W.get(h);W.delete(h);
 const parts=P.streams(raw,codec),ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
 for(const {stream,rows,thickness}of Q){
  const plan=new Set(rows.flatMap(r=>[r.snapshot,...r.spatial.map(o=>o.state)]).map(x=>JSON.stringify(x)));
  const states=new Map(),name=ix.streams.find(x=>x.id===stream).name.replace(/-ResolvedFeatures$/,'-Partition');
  const S=P.sections(parts[name],0,codec).out;
  function store(i,j,v){
   const at=JSON.stringify([i,j]);
   if(plan.has(at))states.set(at,build(v));
  }
  for(const [i,q]of S.entries()){
   if(q.kind!=='partition')continue;
   const bytes=Buffer.from(q.body),model=XT.parse(bytes,true);
   if(model.error)continue;
   store(i,null,model);
   if(S[i+1]?.kind==='deltas')delta(Buffer.from(S[i+1].body),{bytes,parsed:model},XT,(g,live)=>{
    if(g.header[4]===0)store(i,g.id,{...model,nodes:[...live.values()]});
   });
  }
  for(const r of rows)for(const c of r.spatial){
   const a=states.get(JSON.stringify(c.state)),b=states.get(JSON.stringify(r.snapshot));
   if(!a||!b)throw Error('missing model');
   const seed=a.faces.find(f=>f.id===c.source),offset=b.faces.find(f=>f.id===r.face);
   if(!seed||!offset||seed.surface.type!=='bspline'||offset.surface.type!=='offset')throw Error('missing spline faces');
   const normalSign=seed.sameSense?1:-1,L=offset.loops.flatMap(l=>l.coedges.map(e=>e.edge)),evidence=[];
   const K=rangeOf(offset.surface);
   for(const id of [...new Set(L)]){
    const e=b.edges.get(id),line=e.curve.type==='trimmed'?e.curve.basis:e.curve;
    const same=line.type==='spcurve'&&line.surface.node===offset.surface.node;
    const w={id,type:line.type,sameChart:same,samples:0,maxEarlier:0,aboveNanometre:0,domain:null,endResidual:null};
    if(same&&e.v?.every(v=>b.vertices.has(v))){
     const Q=e.v.map(v=>b.vertices.get(v).p);
     w.interval=e.curve.type==='trimmed'?'stored trim':'projected native endpoints';
     const range=e.curve.type==='trimmed'?[e.curve.t0,e.curve.t1]:Q.map(p=>G.curveProject(line,p).t);
     const edgeUV=t=>G.curvePoint(line.c2,t);
     const point=t=>{const uv=edgeUV(t);return G.surfaceEval(offset.surface,uv[0],uv[1]).p;};
     const ends=range.map(point);
     const err=Math.min(Math.max(G.dist(Q[0],ends[0]),G.dist(Q[1],ends[1])),
                        Math.max(G.dist(Q[1],ends[0]),G.dist(Q[0],ends[1])));
     w.endResidual=err;
     if(err<=1e-8){
      const lo=Math.min(...range),hi=Math.max(...range);
      const cuts=[lo,...new Set((line.c2.knots??[]).filter(x=>x>lo&&x<hi)),hi].sort((x,y)=>x-y);
      const sample=[...cuts,...Array.from({length:65},(_,i)=>lo+(hi-lo)*i/64)];
      for(let k=0;k+1<cuts.length;k++)
       for(const t of [0.001,.01,.05,.125,.25,.5,.75,.875,.95,.99,.999])
        sample.push(cuts[k]+t*(cuts[k+1]-cuts[k]));
      let min=Infinity,max=-Infinity;
      for(const t of new Set(sample)){
       const [u,v]=edgeUV(t),p=G.surfaceEval(offset.surface,u,v).p,base=G.surfaceEval(seed.surface,u,v);
       const pred=G.sub(base.p,G.mul(G.unit(G.cross(base.du,base.dv)),normalSign*thickness));
       const error=G.dist(p,pred);
       w.samples++;w.maxEarlier=Math.max(w.maxEarlier,error);w.aboveNanometre+=error>1e-9;
       const q=(v-K[1][0])/(K[1][1]-K[1][0]);min=Math.min(min,q);max=Math.max(max,q);
      }
      w.domain=[min,max];
     }
    }
    evidence.push(w);
   }
   out.push({file:h,code:ix.version,face:r.face,stage:r.snapshot,seed:c.source,previous:c.state,evidence});
  }
 }
}
if(W.size)throw Error('missing fixtures');
console.log(JSON.stringify(out,null,1));
