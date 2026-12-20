'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');
const sha=b=>createHash('sha256').update(b).digest('hex');
const [R,S,ROOT,INPUT]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const P=require(R+'/src/parasolid/partition'),X0=require(R+'/src/parasolid/xt');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:inflateRawSync,inflate:require('node:zlib').inflateSync};
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const A=new Map();
for(const q of JSON.parse(fs.readFileSync(INPUT)).rows){
    const rs=A.get(q.file)??[];rs.push(q);A.set(q.file,rs);
}
const safe=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
const cf=n=>Number(n.match(/Config-(\d+)/)?.[1]??0);
const probes=[0,-4,-2,2,4];
const OUTF=[];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),rows=A.get(h);
    if(!rows)continue;
    A.delete(h);
    const base=L.archive(raw);
    const ole=Z.isOLE2(raw)?O.read(raw):null;
    const all=ole?ole.entries:Z.readDirectory(raw),open=[];
    const entries=all.filter(e=>!ole||e.type===2);
    for(const [slot,e]of entries.entries()){
        if((ole&&e.type!==2)||!/(?:^|\/)Config-\d+-ResolvedFeatures$/.test(e.name))continue;
        if(!rows.some(r=>r.stream===slot&&e.size>=r.end))continue;
        const b=ole?Buffer.from(ole.stream(e)):inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
        assert.equal(e.size,b.length);
        if(!ole)assert.equal(Z.crc32(b),e.crc);
        const digest=sha(b);
        if(rows.some(r=>r.sha===digest))open.push([cf(e.name),b,digest,slot]);
    }
    const A1={...base,names:base.names.filter(n=>safe.test(n)),read(n){assert(safe.test(n));return base.read(n)}};
    const ids=[...new Set(A1.names.map(cf))].sort((a,b)=>a-b);
    const source=L.sourceRows(A1,{ids},false),index=new Map(),snapshots=new Map();
    function withNames(q,rows,k,idx){
        const N=new Map(q.nodes.map(n=>[n.index,n])),topology=new Map();
        const owner=n=>{
            if(n?.type===14)return N.get(n.values.shell??n.values.front_shell)?.values.body;
            if(n?.type!==16)return null;
            const faces=[];
            let fin=N.get(n.values.fin);
            const visited=new Set();
            while(fin?.type===17&&!visited.has(fin.index)){
                visited.add(fin.index);
                faces.push(N.get(N.get(fin.values.loop)?.values.face));
                fin=N.get(fin.values.other);
            }
            const bodyIds=new Set(faces.map(f=>owner(f)).filter(i=>i!==null&&i!==undefined));
            return bodyIds.size===1?[...bodyIds][0]:null;
        };
        for(const at of q.nodes){
            if(at.type!==81)continue;
            const label=N.get(N.get(at.values.definition)?.values.identifier)?.values.string;
            if(!['FACE_ID_2001','EDGE_ID_2001'].includes(label))continue;
            const t=N.get(at.values.owner),body=owner(t);
            if(!body)continue;
            const w=at.values.fields.flatMap(j=>N.get(j)?.type===82?N.get(j).values.values:[]);
            const ns=topology.get(body)??[];
            if(w.length>=5)ns.push([label,t.index,w[1],w[2]>>>0,...w.slice(4)]);
            topology.set(body,ns);
        }
        return rows.map(b=>({...b,k,idx,ns:topology.get(b.ptr)??[]}));
    }
    for(const cfg of ids){
        const s=source.get(cfg),body=[];
        for(const [k,p]of [...s.primary.slice(0,1).map(p=>['primary',p]),...s.local.map(p=>['local',p])]){
            const q=p.parsed;
            if(!q?.terminated||q.error||q.consumed!==q.total)continue;
            body.push(...withNames(q,p.rows,k,p.idx));
        }
        index.set(cfg,body);
        const partition=A1.names.find(n=>/^(?:Contents\/)?(?:Config-\d+-)?Partition$/i.test(n)&&cf(n)===cfg);
        const snaps=[];
        if(partition&&open.some(x=>x[0]===cfg)){
            const chain=P.sections(A1.read(partition),0,codec);
            if(!chain.error)for(let i=0;i+1<chain.out.length;i++){
                const a=chain.out[i],z=chain.out[i+1];
                if(a.kind!=='partition'||z.kind!=='deltas')continue;
                const b=Buffer.from(a.body),first=X0.parse(b,true);
                if(!first.terminated||first.error||first.consumed!==first.total)continue;
                const pending=[];
                const out=delta(Buffer.from(z.body),{bytes:b,parsed:first},X0,(s,live)=>{
                    if(s.header[4]!==0)return;
                    const q={nodes:[...live.values()]};
                    pending.push({section:i,stage:s.id,bodies:withNames(q,L.bodies(q),'prior',i)});
                });
                if(!out.error&&!Object.keys(out.mismatch??{}).length)snaps.push(...pending);
            }
        }
        snapshots.set(cfg,snaps);
    }
    for(const r of rows){
        const exact=open.filter(x=>x[2]===r.sha&&x[3]===r.stream);
        assert.equal(exact.length,1);
        const [cfg,b]=exact[0],snaps=snapshots.get(cfg)??[];
        const at=r.start;
        assert.equal(b.readUInt32LE(at+11),r.atom);
        const pair=(atom,scope)=>scope.filter(x=>x.atom===atom);
        const B=index.get(cfg)??[],bb=pair(r.atom,B);
        const parents=(items)=>r.names.map(n=>items.flatMap(z=>z.ns.filter(y=>y[2]===n[1]&&y[3]===n[2]).map(y=>[z.atom,y[0],y[1],y.slice(4)])));
        const tupleJoin=(items)=>r.names.map(n=>items.flatMap(b=>b.ns.filter(y=>y[2]===n[1]&&y[3]===n[2]&&
                (y.slice(4).join(':')===n[4].slice(0,y.length-4).join(':'))).map(y=>[b.atom,y[0],y[1]])));
        const omit=x=>x.map(({ns,...v})=>v);
        const variants=probes.map(d=>b.readUInt32LE(at+11+d));
        const variants2=probes.map(d=>b.readUInt32LE(at+15+d));
        const prior=variants.map(a=>snaps.filter(s=>pair(a,s.bodies).length));
        const same=prior[0].map(s=>[s.stage,omit(pair(r.atom,s.bodies)),parents(pair(r.atom,s.bodies)).map(x=>x.length),tupleJoin(pair(r.atom,s.bodies)).map(x=>x.length)]);
        OUTF.push({h,cfg,stream:r.stream,start:at,code:r.code,atom:r.atom,second:r.sourceOther,
            own:omit(bb),siblings:ids.filter(i=>i!==cfg).map(i=>[i,omit(pair(r.atom,index.get(i)))]).filter(x=>x[1].length),
            secondOwn:omit(pair(r.sourceOther,B)),
            secondPrior:snaps.filter(s=>r.sourceOther&&pair(r.sourceOther,s.bodies).length).map(s=>s.stage),
            stages:snaps.length,variantHits:variants.map(x=>pair(x,B).length),priorVariantHits:prior.map(s=>s.length),
            secondVariantHits:variants2.map(x=>pair(x,B).length+snaps.filter(s=>pair(x,s.bodies).length).length),
            ptrHits:B.filter(x=>x.ptr===r.atom).length,priorPtrHits:snaps.filter(s=>s.bodies.some(x=>x.ptr===r.atom)).length,
            nowStamp:parents(bb).map(x=>x.length),nowTuple:tupleJoin(bb).map(x=>x.length),same});
    }
}
assert.equal(A.size,0);
console.log(JSON.stringify(OUTF.sort((a,b)=>a.h.localeCompare(b.h)||a.stream-b.stream||a.start-b.start)));
