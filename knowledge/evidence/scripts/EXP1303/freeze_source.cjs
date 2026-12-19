'use strict';

const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const [reader0,root,evidence0,rectProof]=process.argv.slice(2);
const reader=path.resolve(reader0),evidence=path.resolve(evidence0);
const {hash,library}=require(evidence+'/EXP1284/native_selection.cjs');
const R=library(reader,evidence),G=require(reader+'/src/geom/eval');
const prior=fs.readFileSync(rectProof),scope=JSON.parse(prior);
const positions=b=>b.map(p=>{
    const w=Buffer.alloc(12);
    // Native coordinates are metres. Save As binary STL writes millimetres on these controls.
    p.forEach((x,i)=>w.writeFloatLE(1000*x,4*i));
    return w.toString('hex');
});
function polygon(f,m){
    if(f.surface.type!=='plane'||f.loops.length!==1)return null;
    const co=f.loops[0].coedges,n=co.length;
    if(n!==3&&(n<5||n>8))return null;
    const edges=co.map(q=>{
        const e=m.edges.get(q.edge),c=e?.curve?.type==='trimmed'?e.curve.basis:e?.curve;
        if(c?.type!=='line'||e.v?.length!==2)return null;
        return q.sense?e.v:[e.v[1],e.v[0]];
    });
    if(edges.some(e=>!e)||edges.some((q,i)=>q[1]!==edges[(i+1)%n][0]))return null;
    const ids=edges.map(q=>q[0]),p=ids.map(i=>m.vertices.get(i)?.p);
    if(new Set(ids).size!==n||p.some(x=>!x))return null;
    const N=f.surface.n;
    if(p.some(q=>Math.abs(G.dot(G.sub(q,f.surface.p),N))>20e-9))return null;
    const t=G.dot(N,G.cross(G.sub(p[1],p[0]),G.sub(p[2],p[1])));
    if(Math.abs(t)<=1e-18)return null;
    const s=Math.sign(t);
    for(let j=0;j<n;j++)for(let k=0;k<n;k++){
        const h=(j+1)%n;
        if(k===j||k===h)continue;
        if(s*G.dot(N,G.cross(G.sub(p[h],p[j]),G.sub(p[k],p[j])))<=1e-18)return null;
    }
    const bits=positions(p);
    if(new Set(bits).size!==n)return null;
    return {id:f.id,n,body:f.body,nativeLoopOutward:(t>0)===f.sameSense,
        planeSameSense:f.sameSense,analyticSense:f.surface.sense,
        normal:f.sameSense?N:N.map(x=>-x),bits,positions:p.map(q=>q.map(x=>1000*x))};
}
function zig(n,start,sign){
    const q=[start], out=[];
    for(let i=1;i<n;i++)q.push((start+sign*(i%2===1?(i+1)/2:-i/2)+n)%n);
    for(let i=2;i<n;i++)out.push(i%2===0?[q[i-2],q[i-1],q[i]]:[q[i-1],q[i-2],q[i]]);
    return out;
}
const files=[];
for(const row of scope.all){
    const raw=fs.readFileSync(path.join(root,...row.fixture,'model.SLDPRT'));
    assert.equal(hash(raw),row.sha);
    const A=R.archive(raw),sel=R.select(A,null);
    assert.equal(sel.selected,row.config);
    const head=R.sourceRows(A,sel,false).get(sel.selected),M=R.graphSections(head,'native');
    assert(M);
    const body=new Set(R.bodies(M.parsed).filter(b=>b.type==='solid'&&!M.parsed.hidden.includes(b.ptr)).map(b=>b.ptr));
    const polygons=[];
    for(const face of M.M.faces){
        if(!body.has(face.body))continue;
        const p=polygon(face,M.M);
        if(!p)continue;
        const rawFace=M.parsed.nodes.filter(z=>z.type===14&&z.values.node_id===face.id);
        assert.equal(rawFace.length,1);
        const fixed=p.n===3?[[1,2,0]]:zig(p.n,Math.floor(p.n/2),1);
        const candidates=Array.from({length:p.n},(_,k)=>[-1,1].map(sign=>({k,sign,tuples:zig(p.n,k,sign)}))).flat();
        polygons.push({...p,faceSenseToken:rawFace[0].values.sense,fixed,candidates});
    }
    files.push({sha:row.sha,fixture:row.fixture,transport:row.translation.state,code:row.sourceCode,
        stlBytes:row.stlBytes,polygons});
}
console.log(JSON.stringify({rectSourceSha:hash(prior),provenanceSha:scope.provenanceSha,cases:files},null,2));
