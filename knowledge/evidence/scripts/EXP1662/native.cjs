'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),zlib=require('node:zlib');
const [R,S,ROOT,INPUT]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const sha=b=>createHash('sha256').update(b).digest('hex'),codec={inflate:zlib.inflateSync,inflateRaw:zlib.inflateRawSync};
const wanted=new Map();
for(const r of JSON.parse(fs.readFileSync(INPUT)).rows){const list=wanted.get(r.h)??[];list.push(r);wanted.set(r.h,list);}
const same=(a,b)=>Object.is(a,b);
function nativeState(N,IDs){
    const A=new Map(),F=new Map(),mods=new Map();
    function add(m,i,w){const a=m.get(i)??new Set();a.add(w);m.set(i,a);}
    for(const n of N.values()){
        if(n.type!==81)continue;
        const lab=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
        if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID','FACE_ID_2001'].includes(lab))continue;
        const owner=n.values.owner, type=N.get(owner)?.type;
        const words=n.values.fields.flatMap(i=>N.get(i)?.type===82?N.get(i).values.values:[]);
        if(type===12&&words.length===1&&lab!=='FACE_ID_2001')add(lab==='ATOM_ID_2001'?A:mods,owner,words[0]);
        if(type===14&&lab==='FACE_ID_2001'&&words.length>=5&&IDs.has(words[1]))add(F,owner,words[1]);
    }
    const anchors=new Map(),faces=new Set();
    for(const [id,n]of N){
        if(n.type!==14)continue;
        faces.add(id);
        const b=N.get(n.values.shell??n.values.front_shell)?.values.body;
        if(A.get(b)?.size!==1||mods.get(b)?.size!==1)continue;
        const [atom]=A.get(b),[owner]=mods.get(b);
        if(!IDs.has(owner)||!F.get(id)?.has(owner))continue;
        const surface=N.get(n.values.surface);
        if(!surface)continue;
        const v=surface.values, kind=surface.name;
        const radius=kind==='TORUS'?[v.minor_radius]:['CYLINDER','SPHERE'].includes(kind)?[v.radius]:
            kind==='BLENDED_EDGE'&&v.blend_type==='R'?v.range?.map(Math.abs)??[]:[];
        if(!['PLANE','CYLINDER','CONE'].includes(kind))continue;
        const a=anchors.get(owner)??[];
        a.push({atom,body:b,face:id,node:n.values.node_id??null,kind,radius,v});anchors.set(owner,a);
    }
    return {A,mods,faces,anchors};
}
function transitions(b,IDs){
    const sc=P.sections(b,0,codec),out=[],states=[];
    if(sc.error)return {out,states};
    for(let i=0;i<sc.out.length;i++){
        const p=sc.out[i];
        if(p.kind!=='partition')continue;
        const bytes=Buffer.from(p.body),parsed=X.parse(bytes,true);
        if(parsed.error||!parsed.terminated||parsed.consumed!==parsed.total)continue;
        const head=nativeState(new Map(parsed.nodes.map(n=>[n.index,n])),IDs);
        states.push(head);
        if(sc.out[i+1]?.kind!=='deltas')continue;
        const Q=new Map();
        let first=null;
        const d=delta(Buffer.from(sc.out[i+1].body),{bytes,parsed},X,(g,N)=>{
            const S=nativeState(N,IDs);
            const fork=g.header[4]!==0;
            if(g.prev===0&&!fork)first=g.id;
            Q.set(g.id,{s:S,to:g.to,fork});
        });
        if(d.error||Object.keys(d.mismatch??{}).length)continue;
        if(Q.has(first))out.push({later:head,earlier:Q.get(first).s,i,newer:null,older:first,fork:false});
        for(const [id,q]of Q){
            states.push(q.s);
            if(!Q.has(q.to))continue;
            out.push({later:q.s,earlier:Q.get(q.to).s,i,newer:id,older:q.to,fork:q.fork||Q.get(q.to).fork});
        }
    }
    return {states,out};
}
const out=[];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),rows=wanted.get(h);
    if(!rows)continue;
    wanted.delete(h);
    const ole=Z.isOLE2(raw)?O.read(raw):null, entries=ole?ole.entries.filter(e=>e.type===2):Z.readDirectory(raw);
    const allow=/^(?:Contents\/)?(?:Config-\d+-(?:ResolvedFeatures|Partition)|Partition)$/i;
    const read=e=>{
        assert(allow.test(e.name));
        if(ole)return Buffer.from(ole.stream(e));
        const b=zlib.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
        assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;
    };
    const groups=Map.groupBy(rows,r=>r.i);
    for(const [i,list]of groups){
        const rf=entries[i];assert(/^(?:Contents\/)?Config-\d+-ResolvedFeatures$/i.test(rf.name));
        const cfg=Number(rf.name.match(/Config-(\d+)/i)[1]),b=read(rf);
        assert(list.every(q=>q.sha===sha(b)));
        const label=rf.name.replace(/-ResolvedFeatures$/i,'-Partition');
        const exact=entries.filter(e=>e.name===label);
        const generic=entries.filter(e=>/^Partition$/i.test(e.name));
        const part=exact.length===1?exact[0]:exact.length===0&&cfg===0&&generic.length===1&&
            entries.filter(e=>/Config-\d+-ResolvedFeatures$/i.test(e.name)).length===1?generic[0]:null;
        const IDs=new Set(list.flatMap(r=>[r.containing,r.following,r.left]));
        const {states,out:pairs}=part?transitions(read(part),IDs):{states:[],out:[]};
        for(const r of list){
            const {dot,cross,norm,sub,mul}=require(R+'/src/geom/eval');
            const vec=x=>[0,1,2].map(j=>b.readDoubleLE(x+8*j));
            for(const at of [r.a+22,r.a+128]){
                const V=[vec(at),vec(at+24),vec(at+48)], origin=vec(at+72);
                const orient=Math.max(...V.flatMap((u,i)=>V.map((v,j)=>Math.abs(dot(u,v)-(i===j?1:0)))));
                const tests=[];
                for(const owner of [r.containing,r.following]){
                    const q=[];
                    for(const p of pairs){
                        if(p.fork)continue;
                        for(const f of p.later.anchors.get(owner)??[]){
                            const v=f.v;
                            const n=v.normal??v.axis;
                            const pos=v.pvec;
                            if(!Array.isArray(n)||!Array.isArray(pos))continue;
                            const axes=V.map(x=>norm(cross(x,n)));
                            const offset=f.kind==='PLANE'?Math.abs(dot(sub(origin,pos),n)):norm(cross(sub(origin,pos),n));
                            q.push([f.kind,f.face,p.newer,p.older,axes,offset]);
                        }
                    }
                    tests.push([owner,q.length,q.filter(x=>Math.min(...x[4])<1e-12).sort((a,b)=>a[5]-b[5]).slice(0,12)]);
                }
                out.push({i,at,sourceFound:!!part,states:states.length,transitions:pairs.length,orient,det:dot(V[0],cross(V[1],V[2])),tests});
            }
        }
    }
}
assert.equal(wanted.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.i-b.i||a.at-b.at)));
