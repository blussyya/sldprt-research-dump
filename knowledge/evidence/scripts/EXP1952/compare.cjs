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
        if(rows.some(r=>r.stream===slot))open.push([cf(e.name),b,digest,slot]);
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
            if(w.length>=5)ns.push([label,t.index,t.values.node_id,w[0],w[1],w[2]>>>0,...w.slice(4)]);
            topology.set(body,ns);
        }
        const pts=new Map();
        const xyz=n=>{
            const p=N.get(n?.values.point);
            if(n?.name!=='VERTEX'||p?.name!=='POINT'||p.values.owner!==n.index||p.values.pvec?.length!==3)return null;
            const b=Buffer.alloc(24);
            p.values.pvec.forEach((x,i)=>b.writeDoubleLE(x,i*8));
            return b.toString('hex');
        };
        for(const v of q.nodes)if(v.name==='VERTEX'){
            const b=xyz(v);if(b){const list=pts.get(b)??[];list.push([v.index,v.values.owner]);pts.set(b,list);}
        }
        const es=new Map();
        for(const n of q.nodes)if(n.name==='EDGE'){
            const f=N.get(n.values.fin),g=N.get(f?.values.other),t=N.get(f?.values.forward);
            if(f?.name!=='FIN'||f.values.edge!==n.index)continue;
            const a=xyz(N.get(f.values.vertex)),b=xyz(N.get((g?.name==='FIN'&&g.values.edge===n.index?g:t)?.values.vertex));
            if(!a||!b||a===b)continue;
            const key=[a,b].sort().join(':'),list=es.get(key)??[];
            list.push([n.index,n.values.node_id,owner(n)]);es.set(key,list);
        }
        return rows.map(b=>({...b,k,idx,ns:topology.get(b.ptr)??[],pts,es}));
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
        const exact=open.filter(x=>x[3]===r.stream);
        assert.equal(exact.length,1);
        const [cfg,b,sha]=exact[0],snaps=snapshots.get(cfg)??[],a=r.start,z=r.end;
        const {code}=r;
        assert.equal(b.length,r.streamSize);
        const short=p=>b.readUInt16LE(p)>=0x8000&&b.readUInt16LE(p)<0xffff;
        assert(z-a===218&&[-16,-12,154,180,214,216,218].every(d=>short(a+d)));
        assert.equal(b.readUInt16LE(a+154),b.readUInt16LE(a+180));
        assert.equal(b.readUInt32LE(a+20),code);
        assert.equal(b.readUInt16LE(z+2),2);
        const feature=b.readUInt32LE(a-8),stamp=b.readUInt32LE(a-4),atom=b.readUInt32LE(z+9);
        assert.equal(atom,b.readUInt32LE(z+13));
        const expected=[-4,-2,0,2,4].map(d=>[b.readInt32LE(a+d),b.readInt32LE(a+d+4)]);
        const stageCount={same:0,sibling:0},cohorts=new Map(),nm=[];

        const keys=[0,-4,-2,2,4].map(d=>[a+156+d,a+182+d].map(p=>b.subarray(p,p+24).toString('hex')));
        const out=[];
        for(const id of ids)for(const [stage,bb]of [[null,index.get(id)??[]],...(snapshots.get(id)??[]).map(s=>[s.stage,s.bodies])]){
            stageCount[id===cfg?'same':'sibling']++;
            for(const v of bb)if(v.atom===atom)for(const [label,ptr,node,t,f,sec,...w] of v.ns){
                if(f!==feature||sec!==stamp)continue;
                nm.push([id,stage,v.k,v.idx,v.ptr,label,ptr,node,t,w.length,expected.map(([x,y])=>[x===w[0],x===w[0]&&y===w[1]])]);
            }
            const seen=new Set();
            for(const v of bb){
                if(seen.has(v.pts))continue;
                seen.add(v.pts);
                const key=(id===cfg?'same':'sibling')+':'+v.k;
                const acc=cohorts.get(key)??[0,0,0];acc[0]++;acc[1]+=v.pts.size;acc[2]+=v.es.size;cohorts.set(key,acc);
                for(const [i,k]of keys.entries()){
                    const pp=k.map(p=>v.pts.get(p)??[]),ee=v.es.get([...k].sort().join(':'))??[];
                    if(pp.some(x=>x.length)||ee.length)out.push([id,stage,v.k,v.idx,i,pp,ee]);
                }
            }
        }
        OUTF.push({h,i:r.stream,cfg,code,a,z,sha,feature,stamp,atom,stageCount,cohorts:[...cohorts].sort(),names:nm,checks:out});
    }
}
assert.equal(A.size,0);
console.log(JSON.stringify(OUTF.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
