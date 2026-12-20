'use strict';

const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,ROOT,ROWS]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const B=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const sha=b=>createHash('sha256').update(b).digest('hex');
const scopes=new Map(), result=[];
for(const row of JSON.parse(fs.readFileSync(ROWS))){
    if(!scopes.has(row[0]))scopes.set(row[0],[]);
    scopes.get(row[0]).push(row);
}
const txt=v=>Array.isArray(v)?v.join(''):v;
const tol=1e-9;
const BITS=Buffer.alloc(8), mask=(1n<<52n)-1n;
function exact(x){
 assert(Number.isFinite(x)); BITS.writeDoubleLE(x);
 const bits=BITS.readBigUInt64LE(),e=Number((bits>>52n)&2047n);
 const n=e?((bits&mask)|(1n<<52n))<<BigInt(e-1):(bits&mask);
 return (bits>>63n)?-n:n;
}
const vec=x=>x.map(exact);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0n);

for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(k=>k==='not-a-part'||k==='.git'))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),scope=scopes.get(h);
    if(!scope)continue;
    scopes.delete(h);
    const A=L.archive(raw);
    const streams=[];
    for(const [n,e] of A.by){
        const m=/^(?:Contents\/)?Config-(\d+)-ResolvedFeatures$/i.exec(n);
        if(!m)continue;
        const b=A.ole?Buffer.from(O.read(raw).stream(e)):zlib.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:64*1024*1024});
        if(!A.ole){assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);}
        const id=sha(b);
        if(scope.some(q=>q[9]===id))streams.push([id,Number(m[1]),b]);
    }
    const all=new Map();
    for(const [,i,code,a,end,owner,stamp,words,known,d] of scope){
        const stream=streams.filter(s=>s[0]===d);
        assert.equal(stream.length,1);
        const [,config,b]=stream[0],k=[83,owner,stamp,...words].join(':');
        const pt=p=>[p,p+8,p+16].map(j=>b.readDoubleLE(j));
        assert(end-a>=196);
        const points=[pt(a+144),pt(a+170)];
        const shifts=[-4,-2,2,4].map(j=>[pt(a+144+j),pt(a+170+j)]);
        const obj={h,i,code,config,a,end,owner,stamp,words,known,d,points,shifts,stages:0,observations:[],replayRefused:0};
        if(!all.has(config))all.set(config,new Map());
        const bucket=all.get(config);
        if(!bucket.has(k))bucket.set(k,[]);
        bucket.get(k).push(obj);
    }
    for(const [config,count]of all){
        const n=A.exact('Config-'+config+'-Partition')??(config===0?A.exact('Partition'):null);
        if(!n)continue;
        const rc=P.sections(A.read(n),0,{inflate:zlib.inflateSync,inflateRaw:zlib.inflateRawSync});
        assert(!rc.error);
        function examine(nodes,parsed,state,cache){
            const N=new Map(nodes.map(x=>[x.index,x]));
            const views=[];
            for(const j of nodes)if(j.type===81){
                const v=j.values, tag=txt(N.get(N.get(v.definition)?.values.identifier)?.values.string);
                if(tag!=='FACE_ID_2001')continue;
                const face=N.get(v.owner),words=N.get(v.fields?.[2])?.values.values;
                if(face?.type!==14||!words||words.length!==7)continue;
                const refs=count.get([words[0],words[1],words[2]>>>0,...Array.from(words).slice(4)].join(':'));
                if(refs)views.push([face.values.node_id,refs]);
            }
            if(!views.length)return;
            let M;
            try{ M=B.build({...parsed,nodes}); }catch{return;}
            const verts=[...M.vertices.values()];
            for(const [id,refs]of views){
                const faces=M.faces.filter(x=>x.displayId===id);
                if(faces.length!==1)continue;
                const face=faces[0],edges=[...new Set(face.loops.flatMap(l=>(l.coedges??[]).map(e=>e.edge)))].map(e=>M.edges.get(e));
                const scopeV=new Set(edges.flatMap(e=>e.v??[]));
                for(const q of refs){
                    const d=(p)=>{try{const {u,v}=G.surfaceInverse(face.surface,p),r=G.dist(G.surfaceEval(face.surface,u,v).p,p);return r;}catch{return null;}};
                    const tolV=p=>verts.filter(v=>scopeV.has(v.id)&&G.dist(v.p,p)<=tol).map(v=>v.id);
                    const vp=q.points.map(tolV), residual=q.points.map(d), es=edges.filter(e=>e.v&&(vp[0].includes(e.v[0])&&vp[1].includes(e.v[1])||vp[1].includes(e.v[0])&&vp[0].includes(e.v[1]))).map(e=>e.id);
                    const allV=q.points.map(p=>verts.filter(v=>G.dist(v.p,p)<=tol).map(v=>v.id));
                    const allE=[...M.edges.values()].filter(e=>e.v&&(allV[0].includes(e.v[0])&&allV[1].includes(e.v[1])||allV[0].includes(e.v[1])&&allV[1].includes(e.v[0]))).map(e=>e.id);
                    const line=allE.map(k=>{
                        const e=M.edges.get(k);let c=e.curve;
                        while(c.type==='trimmed')c=c.basis;
                        const vv=e.v.map(id=>M.vertices.get(id).p);
                        const q0=G.dist(vv[0],q.points[0]),q1=G.dist(vv[1],q.points[1]);
                        const q2=G.dist(vv[0],q.points[1]),q3=G.dist(vv[1],q.points[0]);
                        const d2=(p,q)=>{const x=vec(p),y=vec(q),d=x.map((t,j)=>t-y[j]);return dot(d,d);};
                        const first=[d2(vv[0],q.points[0]),d2(vv[1],q.points[1])];
                        const second=[d2(vv[0],q.points[1]),d2(vv[1],q.points[0])];
                        const larger=([a,b])=>a>b?a:b;
                        const best=larger(first)<=larger(second)?first:second;
                        return [k,c.type,Math.min(Math.max(q0,q1),Math.max(q2,q3)),G.dist(...vv),best.map(x=>x===0n)];
                    });
                    const shifted=q.shifts.map(pair=>pair.map(p=>verts.filter(v=>G.dist(v.p,p)<=tol).map(v=>v.id)));
                    const shiftedEdges=shifted.map(([u,v])=>[...M.edges.values()].filter(e=>e.v&&
                        (u.includes(e.v[0])&&v.includes(e.v[1])||u.includes(e.v[1])&&v.includes(e.v[0]))).map(e=>e.id));
                    cache.push([q,{state,id,surface:face.surface.type,residual,vertices:vp,edges:es,allV,allE,line,shifted,shiftedEdges}]);
                }
            }
        }
        function commit(cache){for(const [q,v]of cache)q.observations.push(v);}
        for(const [i,sec]of rc.out.entries()){
            if(sec.kind!=='partition')continue;
            const bytes=Buffer.from(sec.body),p=X.parse(bytes,true);
            if(p.error||!p.terminated||p.consumed!==p.total)continue;
            const head=[];examine(p.nodes,p,[i,'head'],head);commit(head);
            if(rc.out[i+1]?.kind!=='deltas')continue;
            const replay=[];
            const r=delta(Buffer.from(rc.out[i+1].body),{bytes,parsed:p},X,(s,live)=>examine([...live.values()],p,[i,s.id],replay));
            if(!r.error&&!Object.keys(r.mismatch??{}).length)commit(replay);
            else for(const q of count.values())for(const x of q)x.replayRefused++;
        }
        for(const q of count.values())for(const x of q){
            const {points,shifts,...y}=x;
            result.push(y);
        }
    }
}
assert.equal(scopes.size,0);
console.log(JSON.stringify(result.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
