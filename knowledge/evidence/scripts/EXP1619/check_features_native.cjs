'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const [R,S,ROOT,PROOF,MODE]=process.argv.slice(2);
const L=require(path.resolve(S,'EXP1284/native_selection.cjs')).library(path.resolve(R),path.resolve(S));
const W=new Map(JSON.parse(fs.readFileSync(PROOF)).rows.filter(r=>r.group===MODE&&r.features.length&&r.ids.length>1).map(r=>[r.h,r]));
const hash=b=>createHash('sha256').update(b).digest('hex');
const safe=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
const out=[];
const bins=list=>Object.fromEntries([...new Set(list)].sort().map(k=>[k,list.filter(v=>v===k).length]));
function inspect(g){
    const M=g.M;
    const V=[...M.vertices.values()].map(v=>{
        const s=Buffer.alloc(24);
        v.p.forEach((n,i)=>s.writeDoubleLE(n,8*i));
        return s.toString('hex');
    }).sort();
    return {N:[M.bodies.length,M.faces.length,M.edges.size,M.vertices.size],pointBits:hash(V.join('')),V,
            faceTypes:bins(M.faces.map(x=>x.surface?.type??'unknown')),
            edgeTypes:bins([...M.edges.values()].map(x=>x.curve?.type??'unknown'))};
}
for(const f of fs.readdirSync(path.resolve(ROOT),{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=hash(raw),q=W.get(h);
    if(!q)continue;
    W.delete(h);
    const base=L.archive(raw);
    const A={...base,names:base.names.filter(n=>safe.test(n)),read(n){assert(safe.test(n));return base.read(n);}};
    const data=L.sourceRows(A,{ids:q.ids},false),states=new Map();
    for(const id of q.ids){
        const s=data.get(id),used=[...s.primary.slice(0,1),...s.local];
        if(!used.length||used.some(x=>!x.parsed?.terminated||x.parsed.consumed!==x.parsed.total))continue;
        const g=L.graphSections(s,'native');
        if(g)states.set(id,inspect(g));
    }
    const own=states.get(q.sel);
    const compare=q.ids.map(i=>{
        const r=states.get(i);
        if(!r)return {cfg:i,status:'nativeSourceUnavailable'};
        const {V,...rest}=r,ov=new Set(own?.V),sv=new Set(V);
        return {cfg:i,...rest,sameCounts:!!own&&r.N.every((n,j)=>n===own.N[j]),
                sameVertexBits:!!own&&r.pointBits===own.pointBits,
                vertexPointSetMiss:own?[V.filter(v=>!ov.has(v)).length,own.V.filter(v=>!sv.has(v)).length]:null,
                sameSurfaceHistogram:!!own&&JSON.stringify(r.faceTypes)===JSON.stringify(own.faceTypes),
                sameCurveHistogram:!!own&&JSON.stringify(r.edgeTypes)===JSON.stringify(own.edgeTypes)};
    });
    out.push({h,sel:q.sel,featuresSelected:q.features,geometry:compare});
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
