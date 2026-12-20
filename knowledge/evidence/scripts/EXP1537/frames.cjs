'use strict';

const assert=require('node:assert/strict'), fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const [R,S,ORI,NET,PROOF]=process.argv.slice(2).map(x=>path.resolve(x));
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

const out=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,f)),h=hash(raw),q=proof.get(h);
 if(!q||q.group!==group)continue;
 proof.delete(h);
 const {M,parsed}=graph(raw,q),nodes=new Map(parsed.nodes.map(x=>[x.index,x]));
 const eq=(a,b)=>a?.length===3 && b?.length===3 && a.every((x,i)=>Object.is(x,b[i]));
 const byId=new Map();
 for(const n of parsed.nodes)if(n.name==='EDGE'){
  if(!byId.has(n.values.node_id))byId.set(n.values.node_id,[]);
  byId.get(n.values.node_id).push(n);
 }
 for(const e of M.edges.values()){
  if(e.curve.type!=='trimmed'||e.curve.basis.type!=='intersection')continue;
  const candidates=[...new Set([e.id,e.displayId].flatMap(id=>byId.get(id)??[]))]
    .filter(n=>nodes.get(n.values.curve)?.values?.node_id===e.curve.node);
  const roots=candidates.filter(n=>nodes.get(n.values.curve)?.name==='TRIMMED_CURVE');
  if(roots.length!==1){out.push({h,group,code:q.code,edge:e.id,skip:'unique raw wrapper'});continue;}
  const w=nodes.get(roots[0].values.curve).values;
  const a=nodes.get(w.basis_curve), v=a.values;
  const r={h,group,code:q.code,edge:e.id,config:q.sel.selected,curve:v.node_id,
    supports:v.surface.map(s=>nodes.get(s)?.name??null).sort()};
  if(a.name!=='INTERSECTION'||v.node_id!==e.curve.basis.node){
   out.push({...r,skip:'basis not joined'});continue;
  }
  const C=nodes.get(v.chart)?.values, x=C?.hvec;
  if(!x||x.length<2||x.length!==C.chart_count||x.some(j=>j.length!==3)||
    !Number.isFinite(C.base_parameter)||!Number.isFinite(C.base_scale)||C.base_scale<=0){
   out.push({...r,skip:'finite chart not joined'});continue;
  }
  const L=[v.start,v.end].map(k=>nodes.get(k)?.values??null),ends=[x[0],x.at(-1)];
  if(!L.every(j=>j?.hvec?.length)){out.push({...r,skip:'limit pointer'});continue;}
  const first=v.sense==='+';assert(v.sense==='+'||v.sense==='-');
  const p=first?[w.point_1,w.point_2]:[w.point_2,w.point_1];
  const t=first?[w.parm_1,w.parm_2]:[w.parm_2,w.parm_1];
  const limits=L.map(j=>j.type).join('');
  const chartLimit=limits==='LL'&&L.every((z,k)=>z.hvec.length===1&&eq(z.hvec[0],ends[k]));
  const endsMatch=p.map((z,i)=>eq(z,ends[i])),wrongOrder=p.map((z,i)=>eq(z,ends[1-i]));
  const param=Object.is(t[0],C.base_parameter),ordered=Number.isFinite(t[0])&&Number.isFinite(t[1])&&t[0]<t[1];
  const full=chartLimit&&endsMatch.every(Boolean)&&param&&ordered;
  const vertex=e.v??[];
  out.push({...r,limits,chartLimit,endsMatch,wrongOrder,param,ordered,
   wholeArchiveSpan:full,basisSense:v.sense,chartPoints:x.length,
   endpointVertexCopies:vertex.length===2&&vertex.every(id=>p.some(z=>eq(M.vertices.get(id)?.p,z)))});

 }
}
console.log(out.sort((a,b)=>a.h.localeCompare(b.h)||a.edge-b.edge).map(x=>JSON.stringify(x)).join('\n'));
