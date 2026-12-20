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
        const exact=open.filter(x=>x[3]===r.stream);
        assert.equal(exact.length,1);
        const [cfg,b,sha]=exact[0],snaps=snapshots.get(cfg)??[],a=r.start,z=r.end;
        const nearby=r.names.filter(([p,t,w])=>p+16+4*w.length===a&&
            w.every((v,j)=>b.readInt32LE(p+16+4*j)===v)).map(([p,t,w])=>[b.readUInt32LE(p+8),b.readUInt32LE(p+12),t,w]);
        const originalName=nearby.length===1?nearby[0]:null;
        if(r.code===9000){
            const short=off=>b.readUInt16LE(off)>=0x8000&&b.readUInt16LE(off)<0xffff;
            assert(b.subarray(a,a+12).every(x=>x===0)&&short(a+12)&&short(a+14));
            assert.equal(b.readUInt16LE(a+14),b.readUInt16LE(z));
            assert.equal(b.readUInt16LE(a+16),2);
            assert.equal(b.readUInt16LE(z+2),2);
            assert(b.subarray(a+18,a+23).equals(b.subarray(z+4,z+9)));
            assert(b.subarray(a+31,a+60).every(x=>x===0));
            assert(b.subarray(a+64,z-2).every(x=>x===0)&&short(z-2));
            const ref=z+48;
            assert(b[ref-3]===0&&short(ref-2)&&b.readUInt16LE(ref+36)===0);
            assert(b.readDoubleLE(ref+20)===1e100&&b.readDoubleLE(ref+28)===1e100);
            const guard=b.readUInt32LE(ref),next=b.readUInt32LE(ref+4),variant=b.readUInt32LE(ref+8);
            assert((guard===1&&next===0||guard===0xffffffff&&next===0xffffffff)&&variant>=1&&variant<=4096);
        }
        const same=[{stage:null,bodies:index.get(cfg)??[]},...snaps];
        const sibling=ids.filter(i=>i!==cfg).map(i=>({stage:null,bodies:index.get(i)??[],cfg:i}));
        const rightAtom=b.readUInt32LE(z+9),otherAtom=b.readUInt32LE(z+13);
        function measure(v,D,role) {
            const out=[];
            for(const {stage,bodies,cfg:otherCfg} of D)for(const body of bodies){
                if(!body.atom||!body.modifier)continue;
                if(v===body.atom){
                    const tied=originalName?body.ns.filter(([kind,ptr,id,t,o,sec,...w])=>
                        [o,sec,t].every((x,i)=>x===originalName[i])&&
                        originalName[3].every((x,i)=>w[i]===x)).map(x=>x.slice(0,3)):[];
                    out.push(['body',stage,body.atom,body.modifier,body.ptr,body.member,tied,otherCfg??null]);
                }
                if(!originalName||body.atom!==rightAtom)continue;
                const [owner,stamp,type,word]=originalName;
                for(const [kind,ptr,id,t,o,s,...w] of body.ns){
                    if(o!==owner||s!==stamp||t!==type||word.length>w.length||word.some((a,i)=>a!==w[i]))continue;
                    if(v===id||v===ptr)out.push([v===id?'nodeId':'transportIndex',stage,body.atom,body.modifier,ptr,id,
                        body.modifier===owner,kind,body.member]);
                }
            }
            return out;
        }
        const checks=r.offsets.map(off=>{
            const v=b.readUInt32LE(a+off);
            return {at:a+off,v,bodyAtomMatchesRight:v===rightAtom,otherAtomMatches:v===otherAtom,
                same:measure(v,same),sibling:measure(v,sibling),shifts:probes.slice(1).map(d=>measure(b.readUInt32LE(a+off+d),same).length)};
        });
        OUTF.push({h,i:r.stream,cfg,code:r.code,a,z,sha,rightAtom,otherAtom,
                    name:originalName,stateCount:same.length,siblingCount:sibling.length,checks});
    }
}
assert.equal(A.size,0);
console.log(JSON.stringify(OUTF.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
