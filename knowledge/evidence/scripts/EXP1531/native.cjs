'use strict';
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto'),assert=require('node:assert/strict');
const [R,S,ROOT]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const h=b=>createHash('sha256').update(b).digest('hex');
const txt=v=>Array.isArray(v)?v.join(''):v;
const rows=[],adj=[];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f))continue;
    const raw=fs.readFileSync(path.join(ROOT,f));
    if(!h(raw).startsWith('300d7f07'))continue;
    const A=L.archive(raw);
    const n=A.exact('Config-0-Partition')??A.exact('Partition');
    const Q=P.sections(A.read(n),0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
    assert(!Q.error);
    const match=new Set([0x2a3838,0x2a383b,0x2a383e,0x2a3841]);
    function scan(nodes,stage,store,edgeStore){
        const N=new Map(nodes.map(n=>[n.index,n]));
        const names=new Map();
        for(const x of nodes){
            if(x.type!==81)continue;
            const tag=txt(N.get(N.get(x.values.definition)?.values.identifier)?.values.string);
            if(!['EDGE_ID_2001','EDGE_PERM_ID_2001','FACE_ID_2001','PS_EDGE_ID_2001'].includes(tag))continue;
            const id=N.get(x.values.owner),w=Array.from(N.get(x.values.fields?.[2])?.values.values??[]);
            if(!id)continue;
            if((w[1]===36&&(w[2]>>>0)===1582106867)||w[1]===225||w.some(q=>match.has(q))){
                const shape=N.get(id.values.curve??id.values.surface);
                if(tag==='FACE_ID_2001'&&w[0]===74&&w[1]===36&&w[2]===1582106867)names.set(id.index,w[4]);
                store.push([stage,tag,id.values.node_id,id.index,w,shape?.name??null,shape?.values.radius??shape?.values.minor_radius??null]);
            }
        }
        for(const v of nodes)if(v.type===16){
            const plus=N.get(v.values.fin),minus=N.get(plus?.values.other);
            const faceA=N.get(plus?.values.loop)?.values.face,faceB=N.get(minus?.values.loop)?.values.face;
            const a=names.get(faceA),b=names.get(faceB);
            if([a,b].every(q=>q>=1&&q<=4)&&a!==b){
                const c=N.get(v.values.curve);
                edgeStore.push([stage,v.values.node_id,[a,b].sort((x,y)=>x-y),c?.name??null,faceA,faceB]);
            }
        }
    }
    for(const [i,sec]of Q.out.entries()){
        if(sec.kind!=='partition')continue;
        const bytes=Buffer.from(sec.body),p=X.parse(bytes,true);
        if(p.error||!p.terminated||p.consumed!==p.total)continue;
        scan(p.nodes,[i,'head'],rows,adj);
        if(Q.out[i+1]?.kind!=='deltas')continue;
        const W=[],E=[];
        const r=delta(Buffer.from(Q.out[i+1].body),{bytes,parsed:p},X,(s,N)=>scan([...N.values()],[i,s.id],W,E));
        if(!r.error&&!Object.keys(r.mismatch??{}).length){rows.push(...W);adj.push(...E);}
    }
}
console.log(JSON.stringify({rows,adj}));
