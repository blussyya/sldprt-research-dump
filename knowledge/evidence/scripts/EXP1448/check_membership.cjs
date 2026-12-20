'use strict';

const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path');
const {createHash}=require('node:crypto'), {execFileSync}=require('node:child_process');
const [R,S,CHECK,ORI,NET]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'), P=require(R+'/src/parasolid/partition');
const X=require(R+'/src/parasolid/xt'), B=require(R+'/src/brep/native');
const hash=b=>createHash('sha256').update(b).digest('hex');
const original=new Set(JSON.parse(fs.readFileSync(CHECK)));
const seen=new Set(),pending=[],inputs={}, unreadable=[];
function denyGhost(A){
    const safe=/^(?:Contents\/)?(?:CMgrHdr2|CMgr|Header2|ModelStamps|Partition|Config-\d+-(?:Partition|ModelHeader|FeatureBodies\/LocalBodies))$/i;
    return {...A,names:A.names.filter(n=>!/-GhostPartition$/.test(n)),
        read(n){assert(safe.test(n));return A.read(n);}};
}
function configBlob(A,k){
    const n=A.exact(k);
    return n?A.read(n).toString('base64'):null;
}
for(const [group,root]of [['original',ORI],['net',NET]]){
    for(const f of fs.readdirSync(root,{recursive:true}).sort()){
        if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(k=>k==='not-a-part'||k==='.git'))continue;
        const full=path.join(root,f), raw=fs.readFileSync(full), h=hash(raw);
        if(group==='original'&&!original.has(h)||group==='net'&&original.has(h)||seen.has(h))continue;
        seen.add(h);
        const a=L.archive(raw);
        if(!a){unreadable.push({h,group,failure:'container'});continue;}
        const A=denyGhost(a);
        assert(Number.isInteger(A.code));
        const cmgr=configBlob(A,'CMgr'),header=configBlob(A,'CMgrHdr2');
        inputs[h]={code:A.code,cmgr,header};
        pending.push({h,group,full,code:A.code});
    }
}
const meta=JSON.parse(execFileSync('python',['-B',path.join(S,'EXP1284/check_cmgr_rows.py'),S],{
    input:JSON.stringify(inputs),maxBuffer:32*1024*1024
}));
function legacy(raw){
    const sig=raw.subarray(0,4).toString('hex');
    if(sig!=='d0cf11e0')return null;
    const a=O.read(raw),source={};
    for(const e of a.entries){
        if(e.type!==2||!/^(?:Default|Config-[0-9]+-Body)$/.test(e.name))continue;
        source[e.name]=Buffer.from(a.stream(e));
    }
    const p=P.legacyBody(source);
    if(!p)return null;
    const parsed=X.parse(Buffer.from(p.inner),true);
    assert(!parsed.error&&parsed.terminated&&parsed.consumed===parsed.total);
    return {M:B.build(parsed),parsed,kind:p.kind};
}
function summary(r){
    if(!r)return null;
    const top=L.T.topology(r.parsed);
    return {faces:r.M.faces.length,bodies:r.M.bodies.length,edges:r.M.edges.size,
        vertices:r.M.vertices.size,checks:top.checks,errors:top.errors.length,
        unresolved:(r.parsed.unresolved??[]).reduce((m,x)=>(m[x.field]=(m[x.field]??0)+1,m),{})};
}
function positions(g,h){
    const a=[...g.M.vertices.values()],b=[...h.M.vertices.values()],bar=1e-9;
    const miss=(p,q)=>p.filter(v=>!q.some(w=>Math.hypot(
        v.p[0]-w.p[0],v.p[1]-w.p[1],v.p[2]-w.p[2])<=bar)).length;
    return {selected:a.length,lowest:b.length,selectedUnmatched:miss(a,b),lowestUnmatched:miss(b,a)};
}
const rows=[];
for(const {h,group,full,code}of pending){
    const raw=fs.readFileSync(full), A=denyGhost(L.archive(raw));
    const sel=L.select(A,meta[h]);
    if(sel.selected===null){
        const l=sel.ids.length===0?legacy(raw):null;
        rows.push({h,group,code,sel,kind:l?.kind??null,native:summary(l)});
        continue;
    }
    const selected=L.sourceRows(A,{ids:[sel.selected]},false).get(sel.selected);
    const live=['primary','local'].flatMap(k=>selected[k].slice(0,k==='primary'?1:Infinity)
        .flatMap(x=>(x.rows??[]).filter(q=>q.faces>0).map(q=>[k,q.member,q.faces,q.ambiguousMember])));
    const graphs=Object.fromEntries(['native','all','explicit'].map(k=>[k,L.graphSections(selected,k)]));
    const variants=Object.fromEntries(Object.entries(graphs).map(([k,g])=>[k,summary(g)]));
    const e=variants.native;
    const faces=live.reduce((v,r)=>v+(r[1]!==0?r[2]:0),0);
    const primaryFaces=live.reduce((v,r)=>v+(r[0]==='primary'&&r[1]!==0?r[2]:0),0);
    const expectedExplicit=live.reduce((v,r)=>v+(r[1]===1?r[2]:0),0);
    if(e&&e.faces!==faces) throw Error('native face inventory mismatch '+h);
    if(variants.explicit&&variants.explicit.faces!==expectedExplicit)throw Error('explicit face inventory mismatch '+h);
    const lower=Math.min(...sel.ids);
    const other=lower===sel.selected?null:L.graphSections(
        L.sourceRows(A,{ids:[lower]},false).get(lower),'native');
    const alternative=summary(other);
    const vertexCompare=other&&graphs.native?positions(graphs.native,other):null;
    const implicit=live.filter(r=>r[1]===null);
    const excluded=live.filter(r=>r[1]===0);
    rows.push({h,group,code,sel,native:e,all:variants.all,explicit:variants.explicit,primaryFaces,
        primaryUnreadable:selected.primary.some(x=>x.notReadable),
        localUnreadable:selected.local.some(x=>x.notReadable),
        localKeptFaces:faces-primaryFaces,lower,alternative,vertexCompare,implicit,excluded});
}
const sorted=rows.sort((a,b)=>a.h.localeCompare(b.h));
process.stdout.write(JSON.stringify({rows:sorted,unreadable},null,1)+'\n');
