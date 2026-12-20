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
 for(const e of M.edges.values()){
  let c=e.curve;while(c.type==='trimmed')c=c.basis;
  if(c.type!=='intersection'||c.surfaces.map(x=>x.type).sort().join('/')!=='bspline/cylinder')continue;
  const r={h,group,code:q.code,edge:e.id,curve:c.node,config:q.sel.selected};
  const hits=parsed.nodes.filter(x=>x.type===38&&x.values.node_id===c.node).filter(x=>
      x.values.surface.every((ptr,i)=>nodes.get(ptr)?.values.node_id===c.surfaces[i].node));
  if(hits.length!==1){out.push({...r,refusal:'ambiguous raw intersection'});continue;}
  const ss=hits[0].values.surface.map(x=>nodes.get(x)),s=ss.find(x=>x.name==='B_SURFACE'),cy=ss.find(x=>x.name==='CYLINDER');
  if(!s||!cy){out.push({...r,refusal:'raw surface types not joined'});continue;}
  const ns=nodes.get(s.values.nurbs).values,v=cy.values;
  if(ns.u_periodic||ns.v_periodic||ns.u_closed||ns.v_closed){out.push({...r,refusal:'closed or periodic spline'});continue;}
  if(!e.v||e.v[0]==null||e.v[1]==null||e.v[0]===e.v[1]){out.push({...r,refusal:'no distinct finite EDGE vertices'});continue;}
  const re=parsed.nodes.filter(x=>x.type===16&&
      (x.values.node_id===e.id||x.values.node_id===e.displayId||x.values.section_node_id===e.displayId)&&
      nodes.get(x.values.curve)?.values.node_id===e.curve.node);
  const points=re.map(x=>{
    const fin=nodes.get(x.values.fin).values, other=nodes.get(fin.other).values;
    return [other.vertex,fin.vertex].map(k=>nodes.get(nodes.get(k).values.point).values.pvec);
  }).filter(pts=>pts.every((p,i)=>p.every((x,k)=>Object.is(x,M.vertices.get(e.v[i]).p[k]))));
  if(points.length!==1){out.push({...r,refusal:'raw EDGE vertex read ambiguous'});continue;}
  const surf=c.surfaces.find(x=>x.type==='bspline');
  const arr=(k,field)=>nodes.get(k).values[field];
  const raw={degree:[ns.u_degree,ns.v_degree],nu:ns.n_u_vertices,nv:ns.n_v_vertices,
    dim:ns.vertex_dim,rat:!!ns.rational,H:arr(ns.bspline_vertices,'vertices'),
    knots:[arr(ns.u_knots,'knots'),arr(ns.v_knots,'knots')],
    mult:[arr(ns.u_knot_mult,'mult'),arr(ns.v_knot_mult,'mult')],
    O:v.pvec,A:v.axis,R:v.radius};
  const uv=(p,near)=>{const x=G.surfaceInverse(surf,p,near);return [x.u,x.v];};
  const seeds=points[0].map(p=>uv(p)),chord=G.sub(points[0][1],points[0][0]),n2=G.dot(chord,chord);
  const chart=c.chart.slice(1,-1).map(p=>{
    const k=n2?Math.max(0,Math.min(1,G.dot(G.sub(p,points[0][0]),chord)/n2)):0.5;
    const [u,v]=seeds[0].map((x,i)=>x+k*(seeds[1][i]-x));
    const a=uv(p,{u,v});
    return [G.dist(G.surfaceEval(surf,...a).p,p)<=1e-9?a:uv(p),p];
  });
  out.push({...r,raw,vertices:points[0],seeds,chart});
 }
}
console.log(out.sort((a,b)=>a.h.localeCompare(b.h)||a.edge-b.edge).map(x=>JSON.stringify(x)).join('\n'));
