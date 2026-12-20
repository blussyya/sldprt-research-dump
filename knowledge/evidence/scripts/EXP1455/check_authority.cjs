'use strict';
const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const [R,S,ROOT,PRIOR]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const src=JSON.parse(fs.readFileSync(PRIOR)).rows.filter(x=>x.group==='original');
const targets=src.filter(x=>x.primaryFaces===0&&x.localKeptFaces>0||x.vertexCompare?.selectedUnmatched===x.vertexCompare?.selected&&x.vertexCompare?.lowestUnmatched===x.vertexCompare?.lowest&&x.native?.faces===x.alternative?.faces&&x.vertexCompare?.selected>0);
assert.equal(targets.length,36);
const expected=new Map(targets.map(x=>[x.h,x])), W=new Map(), inputs={};
const sha=b=>createHash('sha256').update(b).digest('hex');
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),prev=expected.get(h);
    if(!prev||W.has(h))continue;
    const base=L.archive(raw),allowed=/^(?:Contents\/)?(?:CMgrHdr2|CMgr|Header2|ModelStamps|Partition|Config-\d+-(?:Partition|ModelHeader|FeatureBodies\/LocalBodies))$/;
    const A={...base,names:base.names.filter(n=>allowed.test(n)),read(n){assert(allowed.test(n));return base.read(n);}};
    const get=k=>{const n=A.exact(k);return n?A.read(n).toString('base64'):null;};
    inputs[h]={code:A.code,cmgr:get('CMgr'),header:get('CMgrHdr2')};W.set(h,[A,prev]);
}
assert.equal(W.size,36);
const meta=JSON.parse(execFileSync('python',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{input:JSON.stringify(inputs),maxBuffer:8*1024*1024}));
const file=n=>JSON.parse(fs.readFileSync(S+'/EXP174/'+n+'.json'));
const owners=new Map(file('names').map(([h,i,k,,a,z,f])=>[JSON.stringify([h,i,k]),[a,z,f]]));
const oldBodies=file('bodies');
const out=[];
function stable(A,id,record){
    const N=L.sourceRows(A,{ids:[id]},false).get(id);
    const label=N.local.map(({idx,flag,parsed,rows})=>[idx,flag,Boolean(parsed?.terminated&&parsed.consumed===parsed.total),
         (rows??[]).filter(r=>r.faces>0).map(r=>[r.ptr,r.atom,r.modifier,r.type,r.member,r.ambiguousMember,r.faces])]);
    const g=L.graphSections(N,'native');
    assert(g);
    const topo=L.T.topology(g.parsed);
    assert.equal(topo.errors.length,0);
    assert.equal(g.M.faces.length,record.faces);
    return {N,label,g,topo:topo.checks};
}
for(const [h,[A,p]]of [...W].sort((x,y)=>x[0].localeCompare(y[0]))){
    const s=L.select(A,meta[h]), id=s.selected;
    assert.deepEqual(s,p.sel);
    const primary=stable(A,id,p.native);
    const signal=['active','stamps','matching'].map(k=>s[k].length===1&&s[k][0]===id);
    const manager=s.cmgrFirst===id&&s.managerRosterAgrees===true;
    let counter=null;
    if(p.vertexCompare){
        const lower=stable(A,p.lower,p.alternative),a=[...primary.g.M.vertices.values()],b=[...lower.g.M.vertices.values()];
        let min=Infinity;
        for(const v of a)for(const w of b)min=Math.min(min,Math.hypot(...v.p.map((x,k)=>x-w.p[k])));
        assert(min>1e-9);
        const sig=N=>N.primary[0].rows.filter(r=>r.faces>0).map(r=>[r.atom,r.modifier,r.type,r.member,r.faces]);
        counter={lower:p.lower,vertices:[a.length,b.length],minSeparationMetres:min,activePrimary:sig(primary.N),lowerPrimary:sig(lower.N),checks:lower.topo};
    }
    const unmarked=[];
    if(!counter){
        const sections=primary.label.filter(r=>r[3].length>0);
        const atoms=sections.flatMap(r=>r[3].map(b=>b[1]));
        assert(atoms.every(k=>k!==null)&&new Set(atoms).size===atoms.length);
        assert(sections.every(r=>r[2]&&r[1]===0));
        for(const [j,flag,ok,bs]of sections)for(const [ptr,atom,modifier,type,member,ambiguous,count]of bs){
            if(member===1)continue;
            assert(type==='solid'&&member===null&&!ambiguous);
            const short=h.slice(0,8);
            const matches=oldBodies.flatMap(([prefix,i,k,ord,offset,ff,pp,,,,value,faces])=>{
                if(prefix!==short||j!==ord||ff!==flag||pp!==ptr||value!==null||faces!==count)return [];
                const owner=owners.get(JSON.stringify([short,i,k]));
                return owner?.[2]===modifier?[[i,k,ord,offset,...owner]]:[];
            });
            assert(matches.length===1);
            unmarked.push([atom,count,matches[0]]);
        }
    }
    out.push({h,code:p.code,id,signal,manager,faces:p.native.faces,checks:primary.topo,local:primary.label,unmarked,counter});
}
console.log(JSON.stringify(out));

