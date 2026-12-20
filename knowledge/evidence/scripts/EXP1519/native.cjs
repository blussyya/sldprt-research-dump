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
    for(const [,i,code,a,end,owner,stamp,words,positions,d] of scope){
        const stream=streams.filter(s=>s[0]===d);
        assert.equal(stream.length,1);
        const [,config,b]=stream[0],k=[owner,stamp].join(':');
        const pt=p=>[p,p+8,p+16].map(j=>b.readDoubleLE(j));
        assert(positions.length===2&&positions.every(p=>a<=p-24&&p+56<=end));
        const points=positions.map(pt),from=pt(positions[0]+24),scale=b.readDoubleLE(positions[0]+48);
        assert(points[0].every((v,i)=>Object.is(v,points[1][i]))&&
            b.subarray(positions[0]-24,positions[0]+56).equals(b.subarray(positions[1]-24,positions[1]+56)));
        const obj={h,i,code,config,a,end,owner,stamp,words,positions,d,points,from,scale,shifts:[-4,-2,2,4].map(j=>[pt(positions[0]+j),pt(positions[0]+24+j)]),observations:[],replayRefused:0};
        if(!all.has(config))all.set(config,new Map());
        const bucket=all.get(config);
        if(!bucket.has(k))bucket.set(k,[]);
        bucket.get(k).push(obj);
    }
    for(const [config,count]of all){
        const n=A.exact('Config-'+config+'-Partition')??(config===0?A.exact('Partition'):null);
        const rc=P.sections(A.read(n),0,{inflate:zlib.inflateSync,inflateRaw:zlib.inflateRawSync});
        assert(!rc.error);
        function examine(nodes,parsed,state,cache){
            const N=new Map(nodes.map(x=>[x.index,x]));
            const views=[];
            for(const j of nodes)if(j.type===81){
                const v=j.values, tag=txt(N.get(N.get(v.definition)?.values.identifier)?.values.string);
                if(tag!=='FACE_ID_2001')continue;
                const face=N.get(v.owner),words=N.get(v.fields?.[2])?.values.values;
                if(face?.type!==14||!words||words.length<4)continue;
                const refs=count.get([words[1],words[2]>>>0].join(':'));
                if(refs)views.push([face.values.node_id,refs,Array.from(words),N.get(face.values.surface)]);
            }
            if(!views.length)return;
            let M;
            try{ M=B.build({...parsed,nodes}); }catch{return;}
            const verts=[...M.vertices.values()];
            for(const [id,refs,name,rawSupport]of views){
                const faces=M.faces.filter(x=>x.displayId===id);
                if(faces.length!==1)continue;
                const face=faces[0],edges=[...new Set(face.loops.flatMap(l=>(l.coedges??[]).map(e=>e.edge)))].map(e=>M.edges.get(e));
                for(const q of refs){
                    const p=q.points[0];
                    const match=(u)=>verts.filter(v=>G.dist(v.p,u)<=tol).map(v=>v.id);
                    const vertex=match(p),shiftedV=match(G.add(p,G.mul(q.from,q.scale)));
                    const plane=face.surface.type==='plane'?[
                        Math.abs(G.dot(G.sub(p,face.surface.p),face.surface.n)),
                        G.norm(G.cross(q.from,face.surface.n))
                    ]:null;
                    let literalPlane=null;
                    if(rawSupport?.name==='PLANE'&&rawSupport.values.node_id===face.surface.node){
                      const n=vec(rawSupport.values.normal),o=vec(rawSupport.values.pvec);
                      const relative=vec(p).map((x,i)=>x-o[i]),direction=vec(q.from);
                      literalPlane={pointOnPlane:dot(n,relative)===0n,
                         directionParallel:cross(n,direction).every(x=>x===0n),
                         directionUnit:dot(direction,direction)===(1n<<2148n)};
                    }
                    const shiftedPlane=face.surface.type==='plane'?q.shifts.map(([p,n])=>[
                      Math.abs(G.dot(G.sub(p,face.surface.p),face.surface.n)),
                      Math.abs(G.norm(n)-1),G.norm(G.cross(n,face.surface.n))
                    ]):[];
                    const onEdges=[];
                    for(const e of edges){
                        let c=e.curve;while(c.type==='trimmed')c=c.basis;
                        if(c.type==='line'&&e.v?.every(x=>x!==null)){
                          const [u,v]=e.v.map(x=>M.vertices.get(x).p),rel=G.sub(p,u),d=G.sub(v,u),len=G.norm(d),ap=G.unit(d);
                          const t=G.dot(rel,ap),dist=G.norm(G.cross(rel,ap));
                          if(dist<=tol&&t>=-tol&&t<=len+tol)onEdges.push([e.id,dist,G.norm(G.cross(ap,q.from))]);
                        }
                    }
                    cache.push([q,{state,id,surface:face.surface.type,name,plane,literalPlane,shiftedPlane,vertex,shiftedV,onEdges}]);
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
            const {points,from,scale,shifts,...y}=x;
            result.push(y);
        }
    }
}
assert.equal(scopes.size,0);
console.log(JSON.stringify(result.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
