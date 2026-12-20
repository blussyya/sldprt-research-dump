'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const [R,S,ROOT,PROOF]=process.argv.slice(2).map(p=>path.resolve(p));
const lib=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const graphs=JSON.parse(fs.readFileSync(PROOF)).rows.filter(r=>r.length>9);
const hash=b=>createHash('sha256').update(b).digest('hex');
const targets=new Set(graphs.map(r=>r[0]));
const out=[];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=hash(raw);
    if(!targets.delete(h))continue;
    const base=lib.archive(raw);
    const safe=/^(?:Contents\/)?(?:CMgrHdr2|CMgr|Header2|ModelStamps|Partition|Config-\d+-(?:Partition|ModelHeader|FeatureBodies\/LocalBodies))$/i;
    const A={...base,names:base.names.filter(n=>safe.test(n)),read(n){
        assert(safe.test(n));return base.read(n);
    }};
    const scope=graphs.filter(r=>r[0]===h);
    const ids=[...new Set(scope.flatMap(r=>r.slice(5,7)))].sort((a,b)=>a-b);
    const native=new Map();
    const names=lib.sourceRows(A,{ids},true);
    for(const id of ids){
        const past=names.get(id),g=lib.graphSections(past,'native');
        if(!g){native.set(id,null);continue;}
        const N=new Map(g.parsed.nodes.map(r=>[r.index,r]));
        const bodyCount=[...N.values()].filter(r=>r.type===12).length;
        const atoms=[];
        for(const obj of N.values()){
            if(obj.type!==81||N.get(obj.values.owner)?.type!==12)continue;
            if(N.get(N.get(obj.values.definition)?.values.identifier)?.values.string!=='ATOM_ID_2001')continue;
            const v=obj.values.fields.flatMap(p=>N.get(p)?.type===82?Array.from(N.get(p).values.values):[]);
            if(v.length)atoms.push(v[0]);
        }
        native.set(id,{bodyCount,atoms:atoms.sort((a,b)=>a-b),history:past.history,earlierAtoms:[...past.earlierAtoms].sort((a,b)=>a-b),forkAtoms:[...past.forkAtoms].sort((a,b)=>a-b),priorBodySets:[...past.previousLiveSets].sort()});
    }
    for(const r of scope){
        const [,,,a,,id,other,,,roster]=r;
        const keys=roster.map(t=>t[0]);
        const own=native.get(id);
        const sibling=native.get(other);
        const same=x=>x!==null&&JSON.stringify(x.atoms)===JSON.stringify(keys);
        out.push({h,a,id,other,own,sibling,sameOwn:same(own),sameSibling:same(sibling)});
    }
}
assert.equal(targets.size,0);
console.log(JSON.stringify(out));
