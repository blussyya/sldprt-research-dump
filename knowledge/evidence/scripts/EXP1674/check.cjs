'use strict';
const path=require('node:path'),assert=require('node:assert/strict'),readline=require('node:readline');
const {createHash}=require('node:crypto'),z=require('node:zlib');
const [READER,MODE]=process.argv.slice(2);
const R=path.resolve(READER);
const X=require(R+'/src/parasolid/xt'),P=require(R+'/src/parasolid/partition');
const sha=b=>createHash('sha256').update(b).digest('hex'),key=Buffer.from(P.GUID);
const codecs={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const counts={},families={},rows=[],byVersion={},controls={},outcomes={};
function bump(m,k,d=1){m[k]=(m[k]??0)+d;}
function measure(g,b,save){
    const d=new DataView(b.buffer,b.byteOffset,b.length),le=g.header.littleEndian;
    const readPtr=p=>{
        if(p<0||p+2>b.length)return null;
        const a=d.getInt16(p,le);
        if(a>0)return [a-1,2];
        if(a!==0&&p+4<=b.length){
            const hi=d.getInt16(p+2,le);
            if(hi>0)return [hi*32767-a-1,4];
        }
        return null;
    };
    const nodes=new Map(),slots=new Map(),idx=g.spans.filter(s=>s.label==='node_index');
    assert.equal(idx.length,g.nodes.length);
    for(const [i,n] of g.nodes.entries()){
        const [id,w]=readPtr(idx[i].start);
        assert(n.index===id&&idx[i].start+w===idx[i].end&&d.getInt16(n.start,le)===n.type);
        nodes.set(id,n);
    }
    for(const s of g.spans){
        if(s.kind!=='p'||typeof s.value!=='number'||s.start===s.end)continue;
        const n=nodes.get(s.node),k=s.label.slice(n.name.length+1);
        assert.equal(n.name+'.'+k,s.label);
        if(!slots.has(n.index))slots.set(n.index,new Map());
        assert(!slots.get(n.index).has(k));slots.get(n.index).set(k,s);
    }
    const typed=(id,name)=>nodes.get(id)?.name===name?nodes.get(id):null;
    function chain(start,name,next,owner,ring=false){
        if(!start||!typed(start,name))return null;
        const seen=new Set(),list=[];
        let id=start;
        while(id){
            if(seen.has(id))return ring&&id===start?list:null;
            const n=typed(id,name);
            if(!n||!owner(n))return null;
            seen.add(id);list.push(n);
            if(!Number.isInteger(n.values[next]))return null;
            id=n.values[next];
        }
        return ring?null:list;
    }
    const uses=new Map(),frame={},refusals=[];
    function control(group){
        const fields=group.map(([n,k])=>{
            const s=slots.get(n.index)?.get(k),raw=s?readPtr(s.start):null;
            assert(raw&&raw[0]===s.value);
            return [s.start,raw[0],raw[1]];
        });
        for(const sh of [-4,-2,2,4]){
            bump(controls,'complete witness shifts');
            if(fields.every(([p,id,w])=>{const r=readPtr(p+sh);return r?.[0]===id&&r[1]===w;}))
                bump(controls,'complete witness shift matches');
        }
    }
    const by=(n,ks)=>ks.map(k=>[n,k]);
    function witness(n,k,target,how){
        const s=slots.get(n.index)?.get(k);
        assert(s&&s.value===target);
        const raw=readPtr(s.start);
        assert(raw&&raw[0]===target&&s.start+raw[1]===s.end);
        const v=[s.start,s.end,'nativeTopology.'+s.label,s.node,how];
        const same=uses.get(s.start);
        if(same){assert.equal(same[2],v[2]);return;}
        uses.set(s.start,v);
        bump(families,s.label+'.'+how,s.end-s.start);
        bump(frame,how);
        if(target){
            for(const sh of [-4,-2,2,4]){
                const read=readPtr(s.start+sh);
                bump(controls,'shiftReads');
                if(read?.[0]===target&&read[1]===raw[1])bump(controls,'shiftMatches');
            }
        }
    }
    for(const n of g.nodes){
        const v=n.values;
        if(n.name==='BODY'&&v.region){
            bump(outcomes,'bodyRegionCandidate');
            const rs=chain(v.region,'REGION','next',x=>x.values.body===n.index);
            if(!rs||!rs.every((r,j)=>r.values.previous===(rs[j-1]?.index??0))){bump(outcomes,'bodyRegionRefuse');continue;}
            control([[n,'region'],...rs.flatMap(r=>by(r,['body','next','previous']))]);
            witness(n,'region',rs[0].index,'bodyRegionChain');
            for(const r of rs)for(const k of ['body','next','previous'])witness(r,k,r.values[k],'bodyRegionChain');
        }
        if(n.name==='SHELL'&&v.region){
            bump(outcomes,'shellRegionCandidate');
            const r=typed(v.region,'REGION'),body=r?typed(r.values.body,'BODY'):null;
            const list=r?chain(r.values.shell,'SHELL','next',x=>x.values.region===r.index&&x.values.body===body?.index):null;
            if(!list?.some(x=>x.index===n.index)){bump(outcomes,'shellRegionRefuse');refusals.push([n.index,v.region,r?.values.shell??null]);continue;}
            if(list[0].index===n.index)control([[r,'shell'],...list.flatMap(x=>by(x,['region','body','next']))]);
            witness(r,'shell',r.values.shell,'regionShellChain');
            for(const x of list)for(const k of ['region','body','next'])witness(x,k,x.values[k],'regionShellChain');
        }
        if(n.name==='FACE'&&v.loop){
            bump(outcomes,'faceLoopCandidate');
            const ls=chain(v.loop,'LOOP','next',x=>x.values.face===n.index);
            if(!ls){bump(outcomes,'faceLoopRefuse');continue;}
            control([[n,'loop'],...ls.flatMap(l=>by(l,['face','next']))]);
            witness(n,'loop',ls[0].index,'faceLoopChain');
            for(const l of ls)for(const k of ['face','next'])witness(l,k,l.values[k],'faceLoopChain');
        }
        if(n.name==='LOOP'&&v.fin){
            bump(outcomes,'loopFinCandidate');
            const fs=chain(v.fin,'FIN','forward',x=>x.values.loop===n.index,true);
            if(!fs||!fs.every((f,j)=>f.values.backward===fs[(j+fs.length-1)%fs.length].index)){
                bump(outcomes,'loopFinRefuse');continue;
            }
            control([[n,'fin'],...fs.flatMap(f=>by(f,['loop','forward','backward']))]);
            witness(n,'fin',fs[0].index,'loopFinRing');
            for(const f of fs)for(const k of ['loop','forward','backward'])witness(f,k,f.values[k],'loopFinRing');
        }
        if(n.name==='EDGE'&&v.fin){
            bump(outcomes,'edgeFinCandidate');
            const fs=chain(v.fin,'FIN','other',x=>x.values.edge===n.index,true);
            if(!fs||fs.length!==2||fs[0].values.sense===fs[1].values.sense){bump(outcomes,'edgeFinRefuse');continue;}
            control([[n,'fin'],...fs.flatMap(f=>by(f,['edge','other']))]);
            witness(n,'fin',fs[0].index,'edgeFinPair');
            for(const f of fs)for(const k of ['edge','other'])witness(f,k,f.values[k],'edgeFinPair');
        }
        if(n.name==='VERTEX'){
            if(v.point){
                bump(outcomes,'vertexPointCandidate');
                const p=typed(v.point,'POINT');
                if(p?.values.owner===n.index){control([[n,'point'],[p,'owner']]);witness(n,'point',p.index,'vertexPointPair');witness(p,'owner',n.index,'vertexPointPair');}
                else bump(outcomes,'vertexPointRefuse');
            }
            if(v.fin){
                bump(outcomes,'vertexFinCandidate');
                const fs=chain(v.fin,'FIN','next_at_vx',x=>x.values.vertex===n.index);
                if(!fs){bump(outcomes,'vertexFinRefuse');continue;}
                control([[n,'fin'],...fs.flatMap(f=>by(f,['vertex','next_at_vx']))]);
                witness(n,'fin',fs[0].index,'vertexFinChain');
                for(const f of fs)for(const k of ['vertex','next_at_vx'])witness(f,k,f.values[k],'vertexFinChain');
            }
        }
    }
    const out=[...uses.values()].sort((a,b)=>a[0]-b[0]);
    assert(out.every((a,i)=>i===0||out[i-1][1]<=a[0]));
    for(const s of out)bump(byVersion,save,s[1]-s[0]);
    return {out,frame,refusals};
}
async function main(){
 for await(const l of readline.createInterface({input:process.stdin,crlfDelay:Infinity})){
    const [h,i,c,data]=JSON.parse(l),b=Buffer.from(data,'base64');
    bump(counts,'numbered feature streams');
    let rf;
    for(let q=b.indexOf(key);q>=0;q=b.indexOf(key,q+1)){
        if(q<4)continue;
        const a=q-4,end=q+b.readUInt32LE(a);
        if(end>b.length||end-q>8388608)continue;
        const p=P.sections(b.subarray(0,end),a,codecs);
        if(p.error||p.out.length!==1)continue;
        const [s]=p.out;
        if(s.kind!=='plain'&&s.kind!=='partition')continue;
        const t=Buffer.from(s.body),g=X.parse(t,true);
        if(g.error||!g.terminated||g.consumed!==g.total)continue;
        bump(counts,'complete native frames');
        const {out,frame,refusals}=measure(g,t,c);
        if(out.length)bump(counts,'frames with reciprocal topology');
        bump(counts,'typed bytes',out.reduce((n,s)=>n+s[1]-s[0],0));bump(counts,'typed spans',out.length);
        const r={h,i,c,a,end,rf:rf??=sha(b),width:t.length,expanded:sha(t),framesByWitness:frame,refusals,spanDigest:sha(JSON.stringify(out))};
        if(MODE==='orig')r.fields=out;
        rows.push(r);
    }
 }
 console.log(JSON.stringify({counts,families,byVersion,controls,outcomes,rows:rows.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)}));
}
main().catch(e=>{process.stderr.write(String(e.stack)+'\n');process.exitCode=1;});
