'use strict';

const assert=require('node:assert/strict'), fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const [R,S,ORI,NET,PROOF]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),P=require(R+'/src/parasolid/partition');
const X=require(R+'/src/parasolid/xt'),B=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval');
const hash=b=>createHash('sha256').update(b).digest('hex');
const T=1e-9;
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

for(const [group,root] of [['original',ORI],['net',NET]]) for(const f of fs.readdirSync(root,{recursive:true}).sort()){
if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
const raw=fs.readFileSync(path.join(root,f)),h=hash(raw),q=proof.get(h);
if(!q||q.group!==group)continue;
proof.delete(h);
const {M:m,parsed}=graph(raw,q);const N=new Map(parsed.nodes.map(n=>[n.index,n]));
for(const e of m.edges.values()){
let c=e.curve;while(c.type==='trimmed')c=c.basis;
if(c.type!=='intersection')continue;
const pair=c.surfaces.map(s=>s.type).sort().join('/');
if(pair!=='blendBound/cylinder'&&pair!=='blendBound/plane')continue;
const d=c.surfaces.find(s=>s.type==='blendBound'),o=c.surfaces.find(s=>s!==d);
const own=parsed.nodes.filter(x=>x.type===38&&x.values.node_id===c.node).filter(x=>x.values.surface.every((ptr,j)=>N.get(ptr)?.values.node_id===c.surfaces[j].node));
const r={h,group,code:q.code,config:q.sel.selected,edge:e.id,curve:c.node,pair,circular:d.blend?.spine?.type,join:own.length};
if(own.length!==1){console.log(JSON.stringify(r));continue;}
const ir=own[0], ss=ir.values.surface.map(x=>N.get(x));
const b=ss[c.surfaces.indexOf(d)],other=ss[c.surfaces.indexOf(o)];
const ord=N.get(b.values.blend);
const fi=m.faces.filter(f=>f.loops.some(l=>(l.coedges??[]).some(x=>x.edge===e.id)));
const {sub,dot,mul,norm}=G;
function signed(s,p){
 if(s.type==='plane')return dot(sub(p,s.p),s.n);
 if(s.type==='cylinder'){const d=sub(p,s.p);return norm(sub(d,mul(s.a,dot(d,s.a))))-s.r;}
 return null;
}
const selected=d.blend?.surfaces[b.values.boundary];
const material=ord?.values.blend_type==='R'&&d.blend.range.length===2&&
  Math.abs(d.blend.range[0])===Math.abs(d.blend.range[1])&&Math.abs(d.blend.range[0])>0;
const radius=material?Math.abs(d.blend.range[0]):null;
const compare=(pts)=>{
 const rr=pts.map(p=>signed(o,p)),ss=pts.map(p=>signed(selected,p));
 return {n:pts.length,match:rr.filter(x=>x!==null&&Math.abs(x)<=1e-9).length,
     max:Math.max(0,...rr.filter(x=>x!==null).map(Math.abs)),
     selectedComparable:ss.filter(x=>x!==null).length,
     selectedMatch:ss.filter(x=>x!==null&&Math.abs(x)<=1e-9).length};
};
const spine=d.blend?.spine;
const sc=material&&spine.type==='intersection'?spine.chart.map(p=>signed(o,p)):[];
const shoulders={n:sc.length,plus:sc.filter(x=>Math.abs(x-radius)<=1e-9).length,
 minus:sc.filter(x=>Math.abs(x+radius)<=1e-9).length,zero:sc.filter(x=>Math.abs(x)<=1e-9).length,
 worst:Math.max(0,...sc.map(x=>Math.abs(Math.abs(x)-radius)))};
const opIndex=ord?.values.surface?.indexOf(other.index)??-1;
const signScale=opIndex>=0?(other.values.sense==='-'?-1:1)*ord.values.range[opIndex]:null;
const contacts=material&&opIndex>=0?spine.chart.map((p,i)=>{
 const n=o.type==='plane'?o.n:G.unit(sub(sub(p,o.p),mul(o.a,dot(sub(p,o.p),o.a))));
 const contact=sub(p,mul(n,signScale)),reversed=G.add(p,mul(n,signScale));
 const distance=Math.min(Infinity,...c.chart.map(q=>G.dist(q,contact)));
 const opposite=Math.min(Infinity,...c.chart.map(q=>G.dist(q,reversed)));
 const positional=i<c.chart.length?G.dist(c.chart[i],contact):null;
 const reverse=i<c.chart.length?G.dist(c.chart[c.chart.length-1-i],contact):null;
 return [distance,opposite,positional,reverse];
}):[];
const contactStats={n:contacts.length,nearest:contacts.filter(v=>v[0]<=1e-9).length,
 flipped:contacts.filter(v=>v[1]<=1e-9).length,
 forward:contacts.filter(v=>v[2]!==null&&v[2]<=1e-9).length,
 reverse:contacts.filter(v=>v[3]!==null&&v[3]<=1e-9).length,
 maxMatched:Math.max(0,...contacts.map(v=>v[0]).filter(v=>v<=1e-9)),
 signedSpineError:Math.max(0,...sc.map(v=>Math.abs(v-signScale)))};
const rawEdges=parsed.nodes.filter(x=>x.type===16&&(x.values.node_id===e.id||x.values.node_id===e.displayId||x.values.section_node_id===e.displayId)&&
    N.get(x.values.curve)?.values.node_id===e.curve.node);
const rawFin=rawEdges.length===1?[rawEdges[0].values.fin,N.get(rawEdges[0].values.fin).values.other].map(k=>{
 const f=N.get(k),l=N.get(f.values.loop),fa=l?N.get(l.values.face):null;
 return [f.values.sense,fa?.values.node_id??null,fa?.values.surface??null];
}):[];
console.log(JSON.stringify({...r,rawBound:b.values,selector:b.values.boundary,surfKeys:ord?Object.keys(ord.values):null,rawOwner:ord?{id:ord.values.node_id,kind:ord.values.blend_type,sense:ord.values.sense,range:ord.values.range,supports:ord.values.surface,spine:ord.values.spine,start:ord.values.start,end:ord.values.end}:null,
 operands:ord?.values.surface?.map(x=>[N.get(x).name,N.get(x).values.node_id]),other:[other.index,other.name,other.values.node_id],boundPos:c.surfaces.indexOf(d),
 otherSense:other.values.sense,ownerSenses:ord?.values.surface?.map(x=>N.get(x).values.sense),geometricOwner: N.get(b.values.geometric_owner)?.name,otherOperand:ord?.values.surface?.indexOf(other.index),rawFin,ownerPointer:ord?.index,contactStats,actualChart:compare(c.chart),actualVertices:compare((e.v??[]).filter(v=>v!==null).map(v=>m.vertices.get(v).p)),radius,shoulders,fin:fi.map(f=>[f.id,f.surface.type,f.surface.node,f.sameSense]),chart:c.chart.length,range:d.blend?.range}));
}
}
