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
            assert.equal(b.readUInt32LE(q.at),q.values.length);
            assert(q.values.every((k,j)=>b.readUInt32LE(q.at+4+4*j)===k));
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
            const N=new Map(nodes.map(n=>[n.index,n])), B=new Map();
            for(const x of nodes){
                if(x.type!==81||N.get(x.values.owner)?.name!=='BODY')continue;
                const tag=txt(N.get(N.get(x.values.definition)?.values.identifier)?.values.string);
                if(tag!=='ATOM_ID_2001'&&tag!=='LAST_BODY_MODIFYING_FEATURE_ID')continue;
                const vals=x.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
                if(vals.length!==1)continue;
                if(!B.has(x.values.owner))B.set(x.values.owner,{});
                const b=B.get(x.values.owner);
                assert(!Object.hasOwn(b,tag)||b[tag]===vals[0]);
                b[tag]=vals[0];
            }
            return B;
        }
        let refused=0;
        for(const [i,sec]of Q.out.entries()){
            if(sec.kind!=='partition'||Q.out[i+1]?.kind!=='deltas')continue;
            const bytes=Buffer.from(sec.body),p=X.parse(bytes,true);
            if(p.error||!p.terminated||p.consumed!==p.total){refused++;continue;}
            const W=[];
            const r=delta(Buffer.from(Q.out[i+1].body),{bytes,parsed:p},X,(g,N)=>W.push({id:g.id,to:g.to,prev:g.prev,section:i,bodies:scan([...N.values()])}));
            if(r.error||Object.keys(r.mismatch??{}).length){refused++;continue;}
            for(const x of W)metas.set([i,x.id].join(':'),x);
        }
        for(const q of batch){
            const hits=[], all=[];
            for(const st of metas.values())for(const [ptr,orig]of st.bodies){
                const owner=orig.LAST_BODY_MODIFYING_FEATURE_ID, a=orig.ATOM_ID_2001;
                if(![q.before,q.owner,q.after].includes(owner)||!a)continue;
                const chain=[],miss=[],seen=new Set();
                let previous=st;
                while(previous.to){
                    const x=metas.get([st.section,previous.to].join(':'));
                    if(!x||x.prev!==previous.id){miss.push(['broken link',previous.to]);break;}
                    if(seen.has(x.id)){miss.push(['cycle',x.id]);break;}
                    seen.add(x.id);
                    const md=x.bodies.get(ptr);
                    if(!md||!md.ATOM_ID_2001){miss.push(['body absent',x.id]);break;}
                    chain.push([x.id,md.ATOM_ID_2001,md.LAST_BODY_MODIFYING_FEATURE_ID??null]);
                    previous=x;
                }
                const older=[...new Set(chain.map(x=>x[1]).filter(p=>p<a))];
                const raw=[...new Set(chain.map(x=>x[1]))], numericallySorted=[...older].sort((x,y)=>y-x);
                const rec={anchor:[st.section,st.id,ptr,a,owner],older,rawMatch:equal(q.values,raw),
                    numberedMatch:equal(q.values,numericallySorted),reverseMatch:equal(q.values,[...older].reverse()),exact:equal(q.values,older),
                    miss,skippedNewer:[...new Set(chain.map(x=>x[1]).filter(p=>p>a))]};
                all.push(rec);
                if(rec.exact)hits.push({...rec,chain});
            }
            rows.push({q,config,refused,stateCount:metas.size,hits,anchors:all});
        }
    }
}
assert.equal(W.size,0);
console.log(JSON.stringify(rows.sort((a,b)=>a.q.file.localeCompare(b.q.file)||a.q.index-b.q.index||a.q.start-b.q.start)));
