'use strict';
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto'),assert=require('node:assert/strict');
const [R,S,ROOT,IN]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const sha=b=>createHash('sha256').update(b).digest('hex');
const txt=v=>Array.isArray(v)?v.join(''):v;
const rows=[], W=new Map();
const tol=1e-9;
const dot=(a,b)=>a.reduce((p,x,j)=>p+x*b[j],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const sub=(a,b)=>a.map((x,j)=>x-b[j]);
const dist=(a,b)=>Math.hypot(...sub(a,b));
for(const q of JSON.parse(fs.readFileSync(IN)).rows){
    if(!W.has(q.file))W.set(q.file,[]);
    W.get(q.file).push(q);
}
const equal=(a,b)=>a.length===b.length&&a.every((v,i)=>v===b[i]);
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw);
    if(!W.has(h))continue;
    const qs=W.get(h);W.delete(h);
    const A=L.archive(raw), by=new Map();
    for(const [name,e]of A.by){
        const m=/^(?:Contents\/)?Config-(\d+)-ResolvedFeatures$/i.exec(name);
        if(!m)continue;
        const b=A.ole?Buffer.from(O.read(raw).stream(e)):z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:e.size});
        if(!A.ole){assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);}
        const key=sha(b), batch=qs.filter(q=>q.rfSHA256===key);
        if(!batch.length)continue;
        for(const q of batch){
            assert.equal(b.readUInt32LE(q.offsets[0]),q.source[0]);
            assert.equal(b.readUInt32LE(q.offsets[1]),q.source[1]);
            const pt=p=>[0,8,16].map(k=>b.readDoubleLE(p+k));
            const shifts=[-4,-2,2,4];
            q.point=pt(q.offsets[2]);
            q.normal=[16,40,64].map(p=>b.readDoubleLE(q.offsets[3]+p));
            q.shift=shifts.map(d=>pt(q.offsets[2]+d));
            q.nameShifts=shifts.map(d=>[b.readUInt32LE(q.offsets[0]+d),b.readUInt32LE(q.offsets[1]+d)]);
            assert(Math.abs(Math.hypot(...q.normal)-1)<1e-12);
        }
        for(const q of batch){
            if(by.has(q))by.get(q).ambiguous=true;
            else by.set(q,{config:Number(m[1])});
        }
    }
    for(const q of qs)if(!by.has(q))rows.push({q,status:'unread RF'});
    const configs=new Map();
    for(const [q,v] of by){
        if(v.ambiguous){rows.push({q,status:'ambiguous RF archive'});continue;}
        if(!configs.has(v.config))configs.set(v.config,[]);
        configs.get(v.config).push(q);
    }
    for(const [config,batch]of configs){
        const n=A.exact('Config-'+config+'-Partition')??(config===0?A.exact('Partition'):null);
        if(!n){for(const q of batch)rows.push({q,config,status:'no native partition'});continue;}
        const Q=P.sections(A.read(n),0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
        if(Q.error){for(const q of batch)rows.push({q,config,status:'unread native sections'});continue;}
        const metas=new Map();
        function scan(nodes){
            const N=new Map(nodes.map(n=>[n.index,n])), B=new Map(), refs=[];
            for(const x of nodes){
                if(x.type!==81)continue;
                const tag=txt(N.get(N.get(x.values.definition)?.values.identifier)?.values.string);
                if(tag!=='FACE_ID_2001')continue;
                const f=N.get(x.values.owner),s=N.get(f?.values.surface);
                if(f?.name!=='FACE'||s?.name!=='PLANE')continue;
                const w=Array.from(N.get(x.values.fields?.[2])?.values.values??[]);
                if(w.length<5)continue;
                const body=N.get(f.values.shell)?.values.body??N.get(f.values.front_shell)?.values.body;
                const normal=s.values.normal, magnitude=Math.hypot(...normal);
                if(!magnitude)continue;
                refs.push({id:f.values.node_id,body,name:w,p:s.values.pvec,n:normal.map(v=>v/magnitude)});
            }
            return {B,refs};
        }
        let refused=0;
        for(const [i,sec]of Q.out.entries()){
            if(sec.kind!=='partition'||Q.out[i+1]?.kind!=='deltas')continue;
            const bytes=Buffer.from(sec.body),p=X.parse(bytes,true);
            if(p.error||!p.terminated||p.consumed!==p.total){refused++;continue;}
            const W=[{id:'head',to:null,prev:null,section:i,data:scan(p.nodes)}];
            const r=delta(Buffer.from(Q.out[i+1].body),{bytes,parsed:p},X,(g,N)=>W.push({id:g.id,to:g.to,prev:g.prev,section:i,data:scan([...N.values()])}));
            if(r.error||Object.keys(r.mismatch??{}).length){refused++;continue;}
            for(const x of W)metas.set([i,x.id].join(':'),x);
        }
        for(const q of batch){
            const states=[],checks={origin:0,name:0,plusNormalDelta:0,otherOwner:0,allExactNamed:0};
            for(const st of metas.values()){
                const positive=[];
                for(const v of st.data.refs){
                    const pair=[v.name[1],v.name[2]>>>0];
                    const named=pair.every((x,j)=>x===q.source[j]);
                    const parallel=Math.hypot(...cross(v.n,q.normal));
                    if(named)checks.allExactNamed++;
                    if(parallel>tol)continue;
                    const h=p=>Math.abs(dot(sub(p,v.p),v.n));
                    if(named){
                        checks.origin+=q.shift.filter(x=>h(x)<=tol).length;
                        checks.plusNormalDelta+=h(q.point.map((x,i)=>x+q.normal[i]*1e-5))<=tol;
                        const distance=h(q.point);
                        if(distance<=tol)positive.push([v.id,v.body,v.name,distance,parallel]);
                    }else if(h(q.point)<=tol){
                        checks.name+=q.nameShifts.some(r=>r.every((v,i)=>v===pair[i]));
                        checks.otherOwner+=pair[0]===q.owner||pair[0]===q.after;
                    }
                }
                if(positive.length)states.push({stage:[st.section,st.id,st.to,st.prev],positive});
            }
            const {point,normal,shift,nameShifts,...item}=q;
            rows.push({q:item,config,refused,stateCount:metas.size,checks,states});
        }
    }
}
assert.equal(W.size,0);
console.log(JSON.stringify(rows.sort((a,b)=>a.q.file.localeCompare(b.q.file)||a.q.index-b.q.index||a.q.start-b.q.start)));
