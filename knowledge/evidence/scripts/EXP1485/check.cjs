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

const sameVector=(a,b)=>a?.length===b?.length&&a?.every((x,i)=>Object.is(x,b[i]));
const rows=[];
function savedWords(v){
    const words=[];
    function walk(x){
        if(Array.isArray(x))x.forEach(walk);
        else if(typeof x==='number'){const b=Buffer.alloc(8);b.writeDoubleLE(x);words.push(b);}
        else words.push(Buffer.from(String(x)+';','ascii'));
    }
    walk(v);
    return hash(Buffer.concat(words));
}
for(const [group,root] of [['original',ORI],['net',NET]]) {
 for(const name of fs.readdirSync(root,{recursive:true}).sort()) {
    if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
    const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);
    if(!q||q.group!==group)continue;proof.delete(h);
    const {M,parsed}=graph(raw,q),N=new Map(parsed.nodes.map(n=>[n.index,n]));
    const records=new Map();
    for(const n of parsed.nodes)if(n.name==='INTERSECTION'){
        const id=n.values.node_id;
        if(!records.has(id))records.set(id,[]);
        records.get(id).push(n);
    }
    const edges=parsed.nodes.filter(n=>n.name==='EDGE');
    for(const e of M.edges.values()){
        let c=e.curve;while(c.type==='trimmed')c=c.basis;
        if(c.type!=='intersection'||c.surfaces.map(s=>s.type).sort().join('/')!=='cylinder/swept')continue;
        const r={h,code:q.code,group,edge:e.id,curve:c.node,types:[c.start?.type,c.end?.type],wrapped:e.curve.type==='trimmed'};
        const hits=(records.get(c.node)||[]).filter(n=>{
            const v=n.values,l=N.get(v.start)?.values?.hvec?.[0],z=N.get(v.end)?.values?.hvec?.[0];
            return ((!l&&!c.start?.p)||sameVector(l,c.start?.p))
                &&((!z&&!c.end?.p)||sameVector(z,c.end?.p))
                &&v.surface.every((p,i)=>N.get(p).values.node_id===c.surfaces[i].node);
        });
        if(hits.length!==1){rows.push({...r,refused:'no unique native support record'});continue;}
        const ns=hits[0].values.surface.map(i=>N.get(i));
        const tv=ns.find(s=>s.name==='CYLINDER').values,sv=ns.find(s=>s.name==='SWEPT_SURF').values;
        const sc=N.get(sv.section);
        const owners=edges.filter(n=>{
            if(n.values.node_id!==e.id&&n.values.node_id!==e.displayId)return false;
            let c=N.get(n.values.curve);
            while(c?.name==='TRIMMED_CURVE')c=N.get(c.values.basis_curve);
            return c?.index===hits[0].index;
        });
        const res=owners.length===1?N.get(owners[0].values.owner)?.values?.res_linear:null;
        const vertices=e.v?.map(i=>{const v=M.vertices.get(i);return v?[v.p,v.tolerance]:null;})??null;
        const s=c.surfaces.find(k=>k.type==='swept');
        assert.equal(owners.length,1);
        const fin=N.get(owners[0].values.fin).values,op=N.get(fin.other).values;
        const points=[op.vertex,fin.vertex].map(k=>N.get(N.get(k).values.point).values.pvec);
        assert(points.every((v,j)=>sameVector(v,vertices[j][0])));
        const u=(p)=>p?G.surfaceInverse(s,p).u:null;
        const keep={...r,kind:sc.name,vertices,edgeSense:e.sameSense,ownerUnique:owners.length===1,bodyResLinear:res,edgeTolerance:e.tolerance,
          order:ns.map(n=>n.name),senses:ns.map(n=>n.values.sense),short:s.scale,raw:{p:tv.pvec,a:tv.axis,d:sv.sweep,r:tv.radius},
          vus:vertices?.map(p=>u(p?.[0])),lus:[u(c.start?.p),u(c.end?.p)],ends:[c.start?.p,c.end?.p],chart:c.chart.slice(1,-1).map(p=>[u(p),p])};
        if(sc.name==='B_CURVE'){
            const k=N.get(sc.values.nurbs).values;
            keep.section={degree:k.degree,dim:k.vertex_dim,rational:!!k.rational,closed:!!(k.closed||k.periodic),
                 n:k.n_vertices,ctrl:N.get(k.bspline_vertices).values.vertices,m:N.get(k.knot_mult).values.mult,k:N.get(k.knots).values.knots};
        }else if(sc.name==='LINE')keep.section={p:sc.values.pvec,d:sc.values.direction};
        keep.nativeDigest=savedWords([tv.pvec,tv.axis,tv.x_axis,tv.radius,sv.sweep,sv.scale,
          keep.section.ctrl,keep.section.k,keep.section.m,keep.section.n,keep.section.degree,keep.section.rational,
          keep.senses,keep.order,points,keep.edgeSense]);
        rows.push(keep);
    }
 }
}
assert.equal(proof.size,0);
assert.equal(rows.length,165);
for(const r of rows.sort((a,b)=>a.h.localeCompare(b.h)||a.edge-b.edge))console.log(JSON.stringify(r));
