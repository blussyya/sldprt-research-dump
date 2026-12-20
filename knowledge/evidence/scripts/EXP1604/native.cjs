'use strict';
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,ROOT,IN]=process.argv.slice(2).map(p=>path.resolve(p));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const sha=b=>createHash('sha256').update(b).digest('hex');
const txt=v=>Array.isArray(v)?v.join(''):v;
const W=new Map();
for(const line of fs.readFileSync(IN,'utf8').trim().split('\n')){
    if(!line)continue;
    const x=JSON.parse(line);
    if(!W.has(x.file))W.set(x.file,[]);
    W.get(x.file).push(x);
}
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
function name(rows,focus){
    const N=new Map(rows.map(n=>[n.index,n])),at=new Map(),faces=[];
    for(const n of rows){
        if(n.type!==81)continue;
        const t=txt(N.get(N.get(n.values.definition)?.values.identifier)?.values.string);
        const a=N.get(n.values.owner);
        if(t==='ATOM_ID_2001'&&a?.name==='BODY'){
            const vals=n.values.fields.flatMap(k=>N.get(k)?.type===82?Array.from(N.get(k).values.values):[]);
            if(vals.length!==1||!Number.isInteger(vals[0]))continue;
            if(!at.has(a.index))at.set(a.index,new Set());
            at.get(a.index).add(vals[0]);
        }else if(t==='FACE_ID_2001'&&a?.name==='FACE'){
            const raw=N.get(n.values.fields[2])?.values?.values;
            if(raw?.length!==5||raw[0]!==74||raw[3]!==0)continue;
            const k=[raw[1],raw[2]>>>0,raw[4]].join(':');
            if(!focus.has(k))continue;
            const b=N.get(a.values.shell)?.values.body||N.get(a.values.front_shell)?.values.body;
            if(!b)continue;
            faces.push([k,b,a.values.node_id]);
        }
    }
    return faces.flatMap(([k,b,f])=>{
        const a=at.get(b);
        return a?.size===1?[[k,[...a][0],b,f]]:[];
    });
}
const out=[];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw);if(!W.has(h))continue;
    const scope=W.get(h);W.delete(h);
    const A=L.archive(raw);
    const binary=A.ole?O.read(raw):null;
    const E=binary?binary.entries.filter(x=>x.type===2):Z.readDirectory(raw);
    const slot=e=>[e.name,e.start??e.dataStart,e.size,e.compSize??null].join('|');
    for(const q of scope){
        const exactMatches=[...A.by].filter(([n,v])=>/^(?:Contents\/)?Config-(\d+)-ResolvedFeatures$/i.test(n)&&
            E[q.stream]&&slot(v)===slot(E[q.stream]));
        if(exactMatches.length!==1){
            out.push({h,stream:q.stream,code:q.code,refused:'RF slot',rows:[]});continue;
        }
        const [n,e]=exactMatches[0],cfg=Number(/Config-(\d+)/i.exec(n)[1]);
        const b=binary?Buffer.from(binary.stream(e)):z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:e.size});
        assert.equal(sha(b),q.digest);
        const part=A.exact('Config-'+cfg+'-Partition')??(cfg===0?A.exact('Partition'):null);
        if(!part){out.push({h,stream:q.stream,code:q.code,cfg,refused:'native slot',rows:[]});continue;}
        const F=new Set(q.rows.map(([,f,t,v])=>[f,t,v].join(':')));
        const one=P.sections(A.read(part),0,codec);
        if(one.error){out.push({h,stream:q.stream,code:q.code,cfg,refused:'native envelope',rows:[]});continue;}
        const replay=new Map();let read=0,refused=0;
        for(const [i,s]of one.out.entries()){
            if(s.kind!=='partition')continue;
            const bytes=Buffer.from(s.body),p=X.parse(bytes,true);
            if(p.error||!p.terminated||p.total!==p.consumed){refused++;continue;}
            const group=[[null,name(p.nodes,F)]];
            if(one.out[i+1]?.kind==='deltas'){
                const d=delta(Buffer.from(one.out[i+1].body),{bytes,parsed:p},X,(v,N)=>group.push([v.id,name([...N.values()],F)]));
                if(d.error||Object.keys(d.mismatch??{}).length){refused++;continue;}
            }
            read+=group.length;
            for(const [j,rows]of group)for(const [k,a,b,f]of rows){
                if(!replay.has(k))replay.set(k,[]);
                replay.get(k).push([i,j,a,b,f]);
            }
        }
        const rows=[];
        for(const [p,f,t,v,a,shift,alias]of q.rows){
            const all=replay.get([f,t,v].join(':'))??[];
            if(!all.length)continue;
            const matches=all.filter(w=>w[2]===a);
            rows.push({p,observed:all.length,hits:matches,shifted:shift.map(s=>all.some(q=>q[2]===s)),alias:all.some(q=>q[2]===alias),rawAliasEquals:alias===a,
                matchedBodyCount:new Set(matches.map(w=>w[3])).size,expectedAtomCount:new Set(all.map(w=>w[2])).size});
        }
        out.push({h,stream:q.stream,code:q.code,cfg,read,refused,rows});
    }
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.stream-b.stream)));
