'use strict';

const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const {prior}=require('./upstream_1284.cjs');
const {library,hash}=require(path.join(prior,'native_selection.cjs'));
const [reader,evidence,frozen,...roots]=process.argv.slice(2);
const selected=new Map(JSON.parse(fs.readFileSync(frozen)).map(r=>[r.sha,r]));
const A=library(reader,evidence),qnames=['held','net'];
const cohorts={},pending=new Map(),rows=[];
const bump=(x,k,n=1)=>x[k]=(x[k]??0)+n;
const type={1:'solid',2:'wire',3:'sheet',6:'general'};
for(const cohort of qnames){
    const file=path.join(evidence,'EXP1112',cohort+'-native-atoms.json.xz');
    const prior=JSON.parse(execFileSync('xz',['-dc',file],{maxBuffer:32*1024*1024}));
    const c=cohorts[cohort]={};
    for(const q of prior){
        bump(c,'priorTables');
        const s=selected.get(q.file);
        if(!s){bump(c,'outsideIndependentScope');continue;}
        if(s.selection.selected!==q.config){bump(c,'differentConfiguration');continue;}
        if(!q.readHead){bump(c,'priorHeadUnreadable');continue;}
        assert.equal(s.code,q.code);
        if(!pending.has(q.file))pending.set(q.file,[]);
        pending.get(q.file).push({q,cohort});
    }
}
function atoms(groups){
    const out=new Map();
    for(const v of groups)for(const b of v.rows??[]){
        if(b.atom===null)continue;
        if(!out.has(b.atom))out.set(b.atom,[]);
        out.get(b.atom).push({pointer:b.ptr,bodyType:b.type,excluded:b.member===0});
    }
    return out;
}
const cmp=(a,b)=>a.pointer-b.pointer||a.bodyType.localeCompare(b.bodyType);
for(const root of roots)for(const n of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(n)||n.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(root,n)),sha=hash(raw),inputs=pending.get(sha);
    if(!inputs)continue;
    pending.delete(sha);
    const arc=A.archive(raw),cfg=selected.get(sha).selection.selected;
    const r=A.sourceRows(arc,{ids:[cfg]},false).get(cfg),head=atoms(r.primary.slice(0,1)),ghost=atoms(r.ghost);
    for(const {q,cohort} of inputs){
        const T=cohorts[cohort];
        bump(T,'selectedTypedTables');
        const exact=[],priorOnly=[],compact=[];
        for(const h of q.hits){
            const ids=head.get(h.key)??[],old=h.root.map(t=>({pointer:t.ptr,bodyType:type[t.type]??'other',excluded:t.hidden}));
            assert.deepEqual([...ids].sort(cmp),old.sort(cmp));
            if(h.compactOnly){compact.push(h.key);bump(T,'compactOnly');}
            if(!h.root.length&&h.historyStates>0){
                priorOnly.push(h.key);bump(T,'historicalOnly');
                if(ghost.has(h.key))bump(T,'historicalOnlyAlsoInGhost');
            }
            if(h.root.length){
                exact.push(h.key);bump(T,'headAtomKeys');
                bump(T,'visibleHeadAtomKeys',Number(ids.some(x=>!x.excluded)));
                bump(T,'matchesAfterMinus1',Number(head.has(h.key-1)));
                bump(T,'matchesAfterPlus1',Number(head.has(h.key+1)));
                if(ghost.has(h.key))bump(T,'headAlsoInGhost');
            }
        }
        rows.push({sha,cohort,configuration:cfg,cmgrOffset:q.at,headAtomMatches:exact.length,
            historyOnlyAtomMatches:priorOnly.length,compactOnlyKeys:compact.length});
    }
}
assert.equal(pending.size,0);
console.log(JSON.stringify({cohorts,rows:rows.sort((a,b)=>a.sha.localeCompare(b.sha)||a.cmgrOffset-b.cmgrOffset)},null,2));
