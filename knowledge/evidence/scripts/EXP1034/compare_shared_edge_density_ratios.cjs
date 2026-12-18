'use strict';
// EXP-1034. Compare chord-deviation intervals without reading saved triangles.
const fs=require('node:fs'), path=require('node:path'), zlib=require('node:zlib');
const assert=require('node:assert/strict'), {createHash}=require('node:crypto');
const [reader,original,net,...roots]=process.argv.slice(2).map(x=>path.resolve(x));
const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
const P=require(reader+'/src/parasolid/partition'),{build}=require(reader+'/src/brep/native');
const want=new Map(),out=[],stamps=[];
for (const q of [original,net]) for (const r of JSON.parse(fs.readFileSync(q)).rows) {
  if (!want.has(r.file))want.set(r.file,[]);
  want.get(r.file).push(r);
}
const sag=(r,n)=>2*r*Math.sin(Math.PI/(2*n))**2;
const interval=(C,T,n,m)=>[sag(T,m)/sag(C,n-1),sag(T,m-1)/sag(C,n)];
function baseCircle(M,id) {
  const e=M.edges.get(id),c=e.curve.type==='trimmed'?e.curve.basis:e.curve;
  assert.equal(c.type,'circle');
  return c;
}
for (const root of roots) for (const rel of fs.readdirSync(root,{recursive:true})) {
  if (!/\.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,rel)),file=createHash('sha256').update(raw).digest('hex');
  const R=want.get(file);
  if (!R)continue;
  want.delete(file);
  const all=P.streams(raw,codec),entries=Object.entries(all);
  const byKey=k=>entries.find(([n])=>n.split('/').at(-1)===k)?.[1];
  const ms=byKey('ModelStamps'), ds=byKey('DLUpdateStamp');
  const model=ms?.length===12?Buffer.from(ms).readUInt32LE(4):null;
  const display=ds?.length===6?Buffer.from(ds).readUInt32LE(0):null;
  stamps.push({file,code:R[0].code,edges:R.length,twoGrids:R.some(x=>!x.torusOnly),
               model,display,difference:model!==null&&display!==null?model-display:null});
  const targets=R.filter(x=>x.counts[0]>24&&x.counts[0]!==x.counts[1]);
  if (!targets.length)continue;
  const native=Object.fromEntries(entries.filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  const Q=P.extractPrimary(raw,native,codec),M=build(P.assemble(native,Q.name,codec,{}).parsed);
  for (const r of targets) {
    const c=M.faces.find(f=>f.id===r.cylinder), t=M.faces.find(f=>f.id===r.torus);
    assert.equal(c.surface.type,'cylinder');
    assert.equal(t.surface.type,'torus');
    const ids=t.loops.flatMap(l=>l.coedges.map(e=>e.edge));
    assert.equal(ids.length,2);
    assert(ids.includes(r.edge));
    const shared=baseCircle(M,r.edge),free=baseCircle(M,ids.find(i=>i!==r.edge)),[n,m]=r.counts;
    const R={shared:shared.r,free:free.r,major:t.surface.R,fullOuter:t.surface.R+t.surface.r};
    const ratios=Object.fromEntries(Object.entries(R).map(([k,v])=>[k,interval(c.surface.r,v,n,m)]));
    out.push({file,code:r.code,edge:r.edge,cylinder:c.id,torus:t.id,
              bodies:[c.body,t.body],counts:[n,m],radiiMetres:{cylinder:c.surface.r,...R},ratios});
  }
}
assert.equal(want.size,0);
out.sort((a,b)=>a.file.localeCompare(b.file)||a.edge-b.edge);
stamps.sort((a,b)=>a.file.localeCompare(b.file));
const tests={};
for (const k of ['shared','free','major','fullOuter']) {
  const r=out.map(x=>x.ratios[k]),low=Math.max(...r.map(x=>x[0])),high=Math.min(...r.map(x=>x[1]));
  tests[k]={n:r.length,halfFits:r.filter(([a,b])=>a<=.5&&.5<b).length,commonRatio:low<high,
    greatestLower:low,leastUpper:high};
}
console.log(JSON.stringify({tests,stamps,rows:out},null,1));
