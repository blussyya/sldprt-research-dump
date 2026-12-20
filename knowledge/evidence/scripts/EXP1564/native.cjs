'use strict';
const assert=require('node:assert/strict'), fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const [R,S,ROOT,MAP]=process.argv.slice(2).map(p=>path.resolve(p));
const lib=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const graph=JSON.parse(fs.readFileSync(MAP)).rows;
const H=new Set(graph.map(r=>r.h));
const unique=a=>[...new Set(a)].sort((a,b)=>a-b);
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const result=[];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');
    if(!H.delete(h))continue;
    const base=lib.archive(raw);
    const allowed=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
    const A={...base,names:base.names.filter(n=>allowed.test(n)),read(n) {assert(allowed.test(n));return base.read(n);}};
    const work=graph.filter(r=>r.h===h);
    const ids=unique(work.flatMap(r=>[r.cfg,...r.siblings]));
    const byCfg=new Map();
    const seen=lib.sourceRows(A,{ids},true);
    for (const id of ids){
        const source=seen.get(id);
        const groups=[...source.primary.slice(0,1),...source.local];
        const complete=groups.length&&groups.every(r=>r.parsed?.terminated&&r.parsed.consumed===r.parsed.total);
        if(!complete||source.history.rejected){
            byCfg.set(id,{id,available:false,history:source.history});continue;
        }
        const rows=groups.flatMap(r=>r.rows).filter(r=>r.faces>0);
        const completeKeys=rows.every(r=>Number.isInteger(r.atom));
        const native=unique(rows.filter(r=>r.member!==0&&Number.isInteger(r.atom)).map(r=>r.atom));
        const encoded=unique(rows.filter(r=>Number.isInteger(r.atom)).map(r=>r.atom));
        const prior=unique(source.earlierAtoms),fork=unique(source.forkAtoms);
        byCfg.set(id,{id,available:completeKeys,native,encoded,prior,fork,union:unique([...native,...prior]),
            history:source.history,unkeyed:rows.filter(x=>!Number.isInteger(x.atom)).length,
            local:source.local.length,excluded:rows.filter(r=>r.member===0).length});
    }
    for(const row of work){
        const own=byCfg.get(row.cfg),siblings=row.siblings.map(id=>byCfg.get(id));
        const v=own.available;
        result.push({h,cfg:row.cfg,table:row.table,active:row.active,own,
            exactCurrent:v&&eq(own.native,row.keys),
            exactCurrentWithExcluded:v&&eq(own.encoded,row.keys),
            exactUnion:v&&eq(own.union,row.keys),
            siblingChecked:siblings.filter(r=>r.available).map(r=>r.id),
            siblingUnavailable:siblings.filter(r=>!r.available).map(r=>r.id),
            siblingUnionTies:siblings.filter(r=>r.available&&r.history.checkedMain>0&&eq(r.union,row.keys)).map(r=>r.id),
            siblingCurrentTies:siblings.filter(r=>r.available&&eq(r.native,row.keys)).map(r=>r.id),
            absentFromScope:v?row.keys.filter(k=>!own.union.includes(k)):null,
            nativeMissing:v?own.union.filter(k=>!row.keys.includes(k)):null});
    }
}
assert.equal(H.size,0);
console.log(JSON.stringify(result.sort((a,b)=>a.h.localeCompare(b.h)||a.table[0]-b.table[0])));
