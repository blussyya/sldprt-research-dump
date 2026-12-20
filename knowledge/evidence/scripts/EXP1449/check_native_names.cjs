'use strict';

const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path'), z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,ROOT,PROOF]=process.argv.slice(2).map(x=>path.resolve(x));
const Z=require(R+'/src/container/modern'), O=require(R+'/src/container/ole');
const P=require(R+'/src/parasolid/partition'), X=require(R+'/src/parasolid/xt');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const hash=b=>createHash('sha256').update(b).digest('hex');
const scopes=new Map(), rows=[], skipped=[], stats={};
const text=x=>Array.isArray(x)?x.join(''):x;
const inc=k=>stats[k]=(stats[k]??0)+1;
const create=(m,k,v)=>m.get(k)??m.set(k,v).get(k);
for(const q of JSON.parse(fs.readFileSync(PROOF)).records)
    create(create(scopes,q.file,new Map()),q.index,[]).push(q);
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=hash(raw);
    if(!scopes.has(h))continue;
    const spec=scopes.get(h);scopes.delete(h);
    const o=Z.isOLE2(raw)?O.read(raw):null;
    const entries=o?o.entries.filter(e=>e.type===2):Z.readDirectory(raw);
    const A=L.archive(raw);
    for(const [id,qq]of spec){
        const e=entries[id],cfg=e.name.match(/(?:^|\/)Config-([0-9]+)-ResolvedFeatures$/i);
        assert(cfg);
        const b=o?Buffer.from(o.stream(e)):z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:e.size});
        if(!o)assert.equal(Z.crc32(b),e.crc);
        assert(qq.every(q=>q.rfSHA256===hash(b)));
        const c=Number(cfg[1]), n=A.exact('Config-'+c+'-Partition')??(c===0?A.exact('Partition'):null);
        if(!n){skipped.push([h,id,'absent native partition',qq.length]);continue;}
        const W=new Map();
        for(const q of qq){
            const k=q.owner+':'+q.second;
            create(W,k,[]).push(q);
            assert(q.shifts.every((j,k)=>q.words[k].every((v,l)=>v===b.readInt32LE(q.start+j+l*4))));
            const a=q.start-16, signature=b.subarray(a,a+8), literal=q.precedingClass[q.width===1?1:0];
            q.headerShifts=[-4,-2,2,4].filter(j=>a+j>=0&&b.subarray(a+j,a+j+8).equals(signature));
            q.early=[];
            for(let p=b.indexOf(signature);p>=0&&p<literal;p=b.indexOf(signature,p+1)){
                const owner=b.readUInt32LE(p+8), second=b.readUInt32LE(p+12);
                if(owner>0&&second>=700000000&&second<=2200000000)q.early.push(p);
            }
            q.positive=new Map();q.shifted=new Set();q.knownStates=new Set();
        }
        const r=P.sections(A.read(n),0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
        if(r.error){skipped.push([h,id,'unread native sections',qq.length]);continue;}
        function scan(nodes,stage,cache){
            const N=new Map(nodes.map(n=>[n.index,n]));
            for(const v of nodes){
                if(v.type!==81)continue;
                const s=text(N.get(N.get(v.values.definition)?.values.identifier)?.values.string);
                if(s!=='FACE_ID_2001')continue;
                const p=N.get(v.values.owner),key=N.get(v.values.fields[2])?.values.values;
                if(p?.type!==14||!key||key.length<5)continue;
                const wanted=W.get(key[1]+':'+(key[2]>>>0));
                if(!wanted)continue;
                const suffix=Array.from(key).slice(4);
                for(const q of wanted){
                    if(suffix.length!==q.width)continue;
                    const [t,atom,id]=[key[0],key[3],p.values.node_id];
                    const label=JSON.stringify([t,atom,id]);
                    for(let k=0;k<q.shifts.length;k++){
                        if(!suffix.every((v,l)=>v===q.words[k][l]))continue;
                        cache.push([q,label,q.shifts[k],stage]);
                    }
                }
            }
        }
        function consume(cache){
            for(const [q,label,j,s]of cache){
                if(!j){q.positive.set(label,JSON.parse(label));q.knownStates.add(s);}
                else q.shifted.add(j);
            }
        }
        for(const [i,e]of r.out.entries()){
            if(e.kind!=='partition')continue;
            const bytes=Buffer.from(e.body),p=X.parse(bytes,true);
            if(p.error||!p.terminated||p.consumed!==p.total)continue;
            const result=[];
            scan(p.nodes,i+':head',result);consume(result);
            if(r.out[i+1]?.kind!=='deltas')continue;
            const rollback=[];
            const a=delta(Buffer.from(r.out[i+1].body),{bytes,parsed:p},X,(g,N)=>scan([...N.values()],i+':'+g.id,rollback));
            if(a.error||Object.keys(a.mismatch??{}).length){inc('replayRefused');continue;}
            consume(rollback);
        }
        for(const q of qq){
            inc('readByLiteralClass');
            const matches=[...q.positive.values()].sort((a,b)=>a[0]-b[0]||a[1]-b[1]||a[2]-b[2]);
            if(matches.length)inc('match');
            const pair=new Set(matches.map(v=>v[1]+':'+v[2]));
            if(pair.size===1)inc('oneBodyFace');
            if(q.shifted.size)inc('alsoShifted');
            const {start,end,width,precedingClass,code,role,right}=q;
            rows.push({file:h,stream:id,cfg,start,end,width,precedingClass,code,role,right,matches,
                states:[...q.knownStates].sort(),shifted:[...q.shifted].sort(),nativeFaces:pair.size,
                headerShifts:q.headerShifts,earlierHeaders:q.early});
        }
    }
}
assert.equal(scopes.size,0);
rows.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.start-b.start);
process.stdout.write(JSON.stringify({stats,skipped,rows})+'\n');
