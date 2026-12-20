'use strict';

const assert=require('node:assert/strict'), fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const [R,S,ORI,NET,PROOF]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),P=require(R+'/src/parasolid/partition');
const X=require(R+'/src/parasolid/xt'),B=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval');
const hash=b=>createHash('sha256').update(b).digest('hex');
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
const proof=new Map(JSON.parse(fs.readFileSync(PROOF)).rows.map(r=>[r.h,r]));
function words(v){
    if(Array.isArray(v))return v.map(words);
    const b=Buffer.alloc(8);b.writeDoubleLE(v);return b.toString('hex');
}
const limit=(n,M)=>{const v=M.get(n).values;return [v.type,words(v.hvec)];};
for(const [group,root] of [['original',ORI],['net',NET]]) {
 for(const name of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
    const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);
    if(!q||q.group!==group)continue;proof.delete(h);
    const {M,parsed}=graph(raw,q),N=new Map(parsed.nodes.map(n=>[n.index,n]));
    for(const e of M.edges.values()){
        const c=e.curve;
        if(c.type!=='intersection'||c.surfaces.map(s=>s.type).sort().join('/')!=='cylinder/torus')continue;
        const choices=parsed.nodes.filter(n=>{
            if(n.name!=='INTERSECTION'||n.values.node_id!==c.node)return false;
            const v=n.values,starts=N.get(v.start)?.values?.hvec?.[0],ends=N.get(v.end)?.values?.hvec?.[0];
            return JSON.stringify([starts,ends])===JSON.stringify([c.start?.p,c.end?.p])
                &&v.surface.every((k,i)=>(N.get(k).values.node_id===c.surfaces[i].node));
        });
        assert.equal(choices.length,1);
        const v=choices[0].values;
        const supports=v.surface.map(k=>{
            const n=N.get(k),s=n.values;
            assert(s.sense==='-'||s.sense==='+');
            if(n.name==='CYLINDER')return {type:n.name,sense:s.sense,p:words(s.pvec),a:words(s.axis),x:words(s.x_axis),r:words(s.radius)};
            assert.equal(n.name,'TORUS');
            return {type:n.name,sense:s.sense,p:words(s.centre),a:words(s.axis),x:words(s.x_axis),R:words(s.major_radius),r:words(s.minor_radius)};
        });
        const ch=N.get(v.chart).values;
        const vertices=e.v.map(k=>{const n=M.vertices.get(k);return [words(n.p),n.tolerance==null?null:words(n.tolerance)];});
        const stored={supports,curveSense:v.sense,edgeSense:e.sameSense,start:limit(v.start,N),end:limit(v.end,N),vertices,
            edgeTolerance:e.tolerance==null?null:words(e.tolerance)};
        console.log(JSON.stringify({h,group,code:q.code,edge:e.id,curve:c.node,stored,chart:words(ch.hvec)}));
    }
 }
}
assert.equal(proof.size,0);
