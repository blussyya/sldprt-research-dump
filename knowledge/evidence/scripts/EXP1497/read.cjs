'use strict';

const assert=require('node:assert/strict'), fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const [R,S,ORI,NET,PROOF,CUTS,PREV]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),P=require(R+'/src/parasolid/partition');
const X=require(R+'/src/parasolid/xt'),B=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval');
const hash=b=>createHash('sha256').update(b).digest('hex');
const proof=new Map(JSON.parse(fs.readFileSync(PROOF)).rows.filter(r=>r.native?.faces).map(r=>[r.h,r]));
function legacy(raw){
    const a=O.read(raw),sources={};
    for(const e of a.entries)
        if(e.type===2&&/^(?:Default|Config-[0-9]+-Body)$/.test(e.name))sources[e.name]=Buffer.from(a.stream(e));
    const p=P.legacyBody(sources);
    assert(p);
    const v=X.parse(Buffer.from(p.inner),true);
    assert(!v.error&&v.terminated&&v.consumed===v.total);
    return {M:B.build(v),parsed:v};
}
function graph(raw,q){
    if(q.sel.selected===null)return legacy(raw);
    const a=L.archive(raw);
    const safe=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
    const A={...a,names:a.names.filter(n=>safe.test(n)),
        read(n){assert(safe.test(n));return a.read(n);}};
    const r=L.sourceRows(A,{ids:[q.sel.selected]},false).get(q.sel.selected);
    const b=L.graphSections(r,'native');
    assert(b&&b.M.faces.length===q.native.faces);
    return b;
}

const expected=new Map();
for(const l of fs.readFileSync(CUTS,'utf8').trim().split('\n')){
 const r=JSON.parse(l);if(r.status!=='branch sign not shared or near tangent')continue;
 if(!expected.has(r.h))expected.set(r.h,[]);
 expected.get(r.h).push(r);
}
const prior=new Map(JSON.parse(fs.readFileSync(PREV)).map(r=>[r.h+':'+r.edge,r]));
const out=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,f)),h=hash(raw),rows=expected.get(h),q=proof.get(h);
 if(!rows||!q||q.group!==group)continue;
 expected.delete(h);
 const {M,parsed}=graph(raw,q),nodes=new Map(parsed.nodes.map(x=>[x.index,x]));
 for(const r of rows){
  const e=M.edges.get(r.edge);let c=e.curve;while(c.type==='trimmed')c=c.basis;
  const hits=parsed.nodes.filter(x=>x.type===38&&x.values.node_id===c.node).filter(x=>{
    const surface=x.values.surface.map(id=>nodes.get(id));
    return surface.every((z,i)=>z.values.node_id===c.surfaces[i].node);
  });
  if(hits.length!==1){out.push({h,edge:r.edge,status:'raw support join ambiguous'});continue;}
  const support=hits[0].values.surface.map(id=>nodes.get(id).values);
  const i=c.surfaces.findIndex(s=>s.type==='torus'),tv=support[i],p=support[1-i];
  const rawEdges=parsed.nodes.filter(x=>x.type===16&&
      (x.values.node_id===e.id||x.values.node_id===e.displayId||x.values.section_node_id===e.displayId)&&
      nodes.get(x.values.curve)?.values.node_id===e.curve.node);
  const edgePoints=rawEdges.map(x=>{
    const fin=nodes.get(x.values.fin).values, other=nodes.get(fin.other).values;
    return [other.vertex,fin.vertex].map(k=>nodes.get(nodes.get(k).values.point).values.pvec);
  }).filter(pts=>pts.every((p,j)=>p.every((x,k)=>Object.is(x,M.vertices.get(e.v[j]).p[k]))));
  if(edgePoints.length!==1){out.push({h,edge:r.edge,status:'raw EDGE vertex join ambiguous'});continue;}
  const prev=prior.get(h+':'+r.edge);
  if(!prev||prev.status==='certified first merger and return')continue;
  const signs=support.map(z=>z.sense);
  const words=[tv.centre,tv.axis,p.pvec,p.normal,tv.major_radius,tv.minor_radius,...edgePoints[0]].flat();
  const rawBits=Buffer.alloc(8*words.length);
  words.forEach((word,q)=>rawBits.writeDoubleLE(word,q*8));
  const rawDigest=hash(Buffer.concat([rawBits,Buffer.from(JSON.stringify([signs,i,e.sameSense]))]));
  out.push({h,group,edge:r.edge,curve:c.node,code:r.code,prior:prev.status,prevDirections:prev.directions,rawDigest,chart:c.chart.slice(1,-1),
     raw:{center:tv.centre,torusAxis:tv.axis,R:tv.major_radius,r:tv.minor_radius,planePoint:p.pvec,planeNormal:p.normal,
        supports:signs,torusSlot:i,edgeSense:e.sameSense,vertices:edgePoints[0]}});
 }
}
assert.equal(expected.size,0);
console.log(out.sort((a,b)=>a.h.localeCompare(b.h)||a.edge-b.edge).map(x=>JSON.stringify(x)).join('\n'));
