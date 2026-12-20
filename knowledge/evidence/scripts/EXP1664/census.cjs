'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const [R,S,ROOT,NET]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const sha=b=>createHash('sha256').update(b).digest('hex');
const scope=JSON.parse(execFileSync('xz',['-dc',S+'/EXP1448/checked.json.xz'],{maxBuffer:32*1024*1024}));
const W=new Map(scope.rows.filter(r=>r.native).map(r=>[r.h,r]));
const safe=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
const out=[],counts={};
function collect(q,rows,kind,part){
    if(q?.error||!q?.terminated||q.consumed!==q.total)return;
    counts[kind]=(counts[kind]??0)+1;
    const N=new Map(q.nodes.map(n=>[n.index,n]));
    for(const body of rows){
        if(body.type!=='wire'&&!(body.faces===0&&q.nodes.some(n=>n.name==='EDGE'&&n.values.owner===body.ptr)))continue;
        const edges=q.nodes.filter(n=>n.name==='EDGE'&&n.values.owner===body.ptr);
        const curves=Object.fromEntries([...new Set(edges.map(n=>N.get(n.values.curve)?.name??'null'))].map(k=>[k,edges.filter(n=>(N.get(n.values.curve)?.name??'null')===k).length]));
        out.push({...part,kind,body,edges:edges.length,curves,bodyNodeType:N.get(body.ptr)?.values.body_type??null,
                  unresolved:q.unresolved?.length??null,rfc:part.cfg});
    }
}
for(const d of [ROOT,NET])for(const f of fs.readdirSync(d,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const b=fs.readFileSync(path.join(d,f)),h=sha(b),q=W.get(h);if(!q)continue;
    W.delete(h);
    if(q.sel.selected===null){
        const a=O.read(b),src={};
        for(const e of a.entries)if(e.type===2&&/^(?:Default|Config-\d+-Body)$/.test(e.name))src[e.name]=Buffer.from(a.stream(e));
        const p=P.legacyBody(src);
        assert(p);
        const v=X.parse(p.inner,true);
        collect(v,L.bodies(v),'legacy',{h,code:q.code,cfg:null,kind:q.kind,section:0,group:q.group});
    }else{
        const A=L.archive(b);
        assert(A);
        const safeA={...A,names:A.names.filter(n=>safe.test(n)),read(n){assert(safe.test(n));return A.read(n);}};
        const cfg=q.sel.selected,r=L.sourceRows(safeA,{ids:[cfg]},false).get(cfg);
        const base={h,code:q.code,cfg,group:q.group};
        if(r.primary[0]?.parsed)collect(r.primary[0].parsed,r.primary[0].rows,'primary',{...base,section:r.primary[0].idx});
        for(const x of r.local)if(x.parsed)collect(x.parsed,x.rows,'local',{...base,section:x.idx});
    }
}
assert.equal(W.size,0);
console.log(JSON.stringify({counts,rows:out.sort((a,b)=>a.h.localeCompare(b.h)||a.body.ptr-b.body.ptr||a.section-b.section)}));
