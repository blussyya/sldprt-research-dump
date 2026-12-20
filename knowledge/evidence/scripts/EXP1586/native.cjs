'use strict';
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,ROOT,IN]=process.argv.slice(2).map(p=>path.resolve(p));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const sha=b=>createHash('sha256').update(b).digest('hex'),codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const I=JSON.parse(fs.readFileSync(IN)).rows;
const todo=new Set(I.map(r=>r.h)),out=[];
const widths={40:2,47:2,72:1,74:1,77:1,81:3,83:3};
const txt=v=>Array.isArray(v)?v.join(''):v;
const key=(x,y)=>x+':'+y;
function labels(nodes,wanted){
    const N=new Map(nodes.map(n=>[n.index,n])),index=new Map();
    for(const r of nodes){
        if(r.type!==81||txt(N.get(N.get(r.values.definition)?.values.identifier)?.values.string)!=='FACE_ID_2001')continue;
        const f=N.get(r.values.owner),w=N.get(r.values.fields[2])?.values?.values;
        if(f?.type!==14||!w||!widths[w[0]]||w.length<4+widths[w[0]])continue;
        const k=key(w[1],w[2]>>>0);
        if(!wanted.has(k))continue;
        const geom=Array.from(w).slice(4,4+widths[w[0]]);
        const body=N.get(f.values.shell||f.values.front_shell)?.values.body;
        const face=f.values.section_node_id??f.values.node_id??f.index;
        if(!index.has(k))index.set(k,[]);
        index.get(k).push([w[0],body??null,face,geom]);
    }
    return index;
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw);
    if(!todo.delete(h))continue;
    const A=L.archive(raw),ole=Z.isOLE2(raw)?O.read(raw):null;
    const all=ole?ole.entries.filter(e=>e.type===2):Z.readDirectory(raw);
    const scope=I.filter(r=>r.h===h);
    const wanted=new Set(scope.map(q=>key(q.fid,q.stamp)));
    const safe=/^(?:Contents\/)?(?:Partition|Config-\d+(?:-Partition)?)$/i;
    const read=n=>{
        assert(safe.test(n));
        const e=all.find(x=>x.name===n);
        assert(e);
        const b=ole?Buffer.from(ole.stream(e)):z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:e.size});
        if(!ole){assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);}
        return b;
    };
    const ids=new Map();
    for(const n of A.names){
        const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);
        if(!m)continue;
        const cfg=Number(m[1]??0);
        if(ids.has(cfg)){ids.set(cfg,null);continue;}
        ids.set(cfg,n);
    }
    const allCfg=new Map();
    for(const [cfg,n]of ids){
        if(!n)continue;
        const chain=P.sections(read(n),0,codec);
        if(chain.error)continue;
        const recorded=[];
        const owned=new Map();
        function inspect(nodes,section,stage){
            const x=labels(nodes,wanted);
            recorded.push([section,stage]);
            for(const [k,refs]of x){
                if(!owned.has(k))owned.set(k,[]);
                owned.get(k).push(...refs.map(ref=>[section,stage,ref]));
            }
        }
        let rejections=0;
        for(const [index,p]of chain.out.entries()){
            if(p.kind!=='partition')continue;
            const bytes=Buffer.from(p.body),V=X.parse(bytes,true);
            if(V.error||!V.terminated||V.consumed!==V.total){rejections++;continue;}
            inspect(V.nodes,index,null);
            if(chain.out[index+1]?.kind!=='deltas')continue;
            const pending=[];
            const d=delta(Buffer.from(chain.out[index+1].body),{bytes,parsed:V},X,
                (g,v)=>pending.push([g.id,[...v.values()]]));
            if(d.error||Object.keys(d.mismatch??{}).length){rejections++;continue;}
            for(const [id,here]of pending)inspect(here,index,id);
        }
        if(recorded.length)allCfg.set(cfg,{recorded:recorded.length,owned,rejections});
    }
    const rf=new Map();
    for(const q of scope){
        let data=rf.get(q.cfg);
        if(!data){
            const n=A.exact('Config-'+q.cfg);
            data=read(n);rf.set(q.cfg,data);
        }
        assert.equal(sha(data),q.digest);
        assert.equal(data.readUInt32LE(q.a-8),q.fid);assert.equal(data.readUInt32LE(q.a-4),q.stamp);
        const own=allCfg.get(q.cfg);
        const k=key(q.fid,q.stamp);
        const compared=[];
        for(const [cfg,A0]of allCfg){
            const R=A0.owned.get(k)??[];
            const tests=q.words.map(w=>R.filter(([, ,r])=>r[3].every((v,i)=>v===w[i])));
            if(!tests.some(x=>x.length))continue;
            const compact=tests.map(test=>{
                const T=new Map();
                for(const [section,stage,r]of test){
                    const pos=r.slice(0,3).join(':');
                    if(!T.has(pos))T.set(pos,{ref:r.slice(0,3),count:0,first:[section,stage],head:false});
                    const v=T.get(pos);v.count++;v.head||=stage===null&&section===0;
                }
                return [...T.values()];
            });
            compared.push({cfg,tests:compact});
        }
        out.push({h,i:q.i,cfg:q.cfg,a:q.a,z:q.z,source:[q.fid,q.stamp],ownStates:own?.recorded??0,
            ownOwnerPresent:!!own?.owned.has(k),otherStates:[...allCfg].filter(([cfg])=>cfg!==q.cfg).map(([cfg,A0])=>[cfg,A0.recorded]),
            ownRejected:own?.rejections??0,compared});
    }
}
assert.equal(todo.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
