'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const [R,S,ROOT,PROOF,MODE]=process.argv.slice(2);
const root=path.resolve(ROOT),r=path.resolve(R),s=path.resolve(S);
const L=require(s+'/EXP1284/native_selection.cjs').library(r,s);
const G=require(r+'/src/geom/eval');
const sha=b=>createHash('sha256').update(b).digest('hex');
const all=JSON.parse(fs.readFileSync(PROOF)).rows.filter(q=>q.g===MODE);
const selected=new Set(all.map(q=>q.h));
const forced=new Set(['03afebf4','c613782b','9256e7af','ee4a3786','fcc559b2','b2928e16','f2a1ed2a']);
for(const q of all)if(forced.has(q.h.slice(0,8)))selected.add(q.h);
const want=new Set([...selected].filter(h=>all.some(q=>q.h===h&&q.boxes.length===1&&q.scope!==null)));
const out=[];
const TAU=2*Math.PI;
const allowed=/^(?:Contents\/)?(?:Header2|Partition|Config-\d+-(?:ModelHeader|Partition|FeatureBodies\/LocalBodies))$/i;
const len=v=>Math.hypot(...v);
function bounds(g){
    if(!g||!g.M.faces.length)return null;
    const M=g.M;
    const curveTypes=new Set();
    const es=new Set(M.faces.flatMap(f=>f.loops.flatMap(l=>l.coedges.map(c=>c.edge))));
    if(!es.size)return null;
    const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
    function grow(v){
        if(!v?.every(Number.isFinite))return;
        v.forEach((x,i)=>{lo[i]=Math.min(lo[i],x);hi[i]=Math.max(hi[i],x);});
    }
    const unknown={};
    const reject=ty=>unknown[ty]=(unknown[ty]??0)+1;
    for(const id of es){
        const E=M.edges.get(id);
        if(!E){reject('missingEdge');continue;}
        const C=E.curve;
        curveTypes.add(C?.type??'none');
        const vertex=E.v?.map(v=>M.vertices.get(v)?.p);
        if(vertex?.length===2)vertex.forEach(grow);
        if(C?.type==='line'){
            if(vertex?.some(v=>!v)||vertex?.length!==2)reject('lineWithoutTwoVertices');
            continue;
        }
        if(!['circle','ellipse'].includes(C?.type)||E.v!==null||E.domain){
            reject(C?.type??'noCurve');continue;
        }
        const Y=G.unit(G.cross(C.n,C.x));
        const a=C.r??C.r1,b=C.r??C.r2;
        if(!Number.isFinite(a)||!Number.isFinite(b)||!(a>0&&b>0)){reject('badConic');continue;}
        const ext=C.c.map((_,i)=>Math.hypot(a*C.x[i],b*Y[i]));
        grow(G.sub(C.c,ext));grow(G.add(C.c,ext));
    }
    if(!lo.every(Number.isFinite)||!hi.every(Number.isFinite))return null;
    const centre=lo.map((v,i)=>(v+hi[i])/2);
    const radius=len(G.sub(hi,lo))/2;
    return {lo,hi,centre,radius,unknown,curves:[...curveTypes].sort(),faces:M.faces.length,edges:es.size,
            surfaces:[...new Set(M.faces.map(f=>f.surface?.type??'unknown'))].sort()};
}
function compare(b,p,A){
    if(!A)return null;
    if(p<0||p+80>b.length)return null;
    const D=Array.from({length:10},(_,j)=>b.readDoubleLE(p+8*j));
    if(!D.every(Number.isFinite))return null;
    const e=D.map((v,i)=>Math.abs(v-[...A.centre,...A.hi,...A.lo,A.radius][i]));
    const exactBits=D.every((v,i)=>Object.is(v,[...A.centre,...A.hi,...A.lo,A.radius][i]));
    const fullyAnalytic=!Object.keys(A.unknown).length;
    return {residual:[Math.max(...e.slice(0,3)),Math.max(...e.slice(3,9)),e[9]],exactBits,
            fullyAnalytic,curves:A.curves,unknown:A.unknown,faces:A.faces,edges:A.edges,surfaces:A.surfaces};
}
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f))continue;
    const raw=fs.readFileSync(path.join(root,f)),h=sha(raw);
    if(!want.delete(h))continue;
    const q=all.filter(x=>x.h===h&&x.boxes.length===1&&x.scope!==null);
    const base=L.archive(raw);
    const A={...base,names:base.names.filter(n=>allowed.test(n)),read(n){
        assert(allowed.test(n));return base.read(n);
    }};
    const ids=[...new Set(A.names.flatMap(n=>{
        const m=/^(?:Contents\/)?Config-(\d+)-(?:ModelHeader|Partition|FeatureBodies\/LocalBodies)$/i.exec(n);
        return m?[Number(m[1])]:/(?:^|\/)Partition$/.test(n)?[0]:[];
    }))].sort((a,b)=>a-b);
    const native=L.sourceRows(A,{ids},false),boundary=new Map();
    for(const id of ids){
        const v=native.get(id);
        const used=[...v.primary.slice(0,1),...v.local];
        const g=used.length&&used.every(w=>w.parsed?.terminated&&w.parsed.consumed===w.parsed.total)?
            L.graphSections(v,'native'):null;
        boundary.set(id,bounds(g));
    }
    for(const row of q){
        const header=row.cfg<0;
        const n=A.exact(header?'Header2':'Config-'+row.cfg+'-ModelHeader');
        const b=A.read(n);
        assert.equal(sha(b),row.digest);
        const offset=row.after+row.boxes[0][0];
        const owner=header?row.scope:row.cfg;
        const byConfig=Object.fromEntries(ids.map(i=>[i,compare(b,offset,boundary.get(i))]));
        const target=boundary.get(owner);
        const shifted=[-4,-2,2,4].map(d=>compare(b,offset+d,target));
        out.push({h,c:row.c,cfg:row.cfg,owner,offset,byConfig,shifted,digest:row.digest});
    }
}
assert.equal(want.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.cfg-b.cfg)));
