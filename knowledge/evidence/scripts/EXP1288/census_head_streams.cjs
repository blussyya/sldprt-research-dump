'use strict';

const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {prior}=require('./upstream_1284.cjs');
const {library,hash}=require(path.join(prior,'native_selection.cjs'));
const [reader,evidence,original,...inputs]=process.argv.slice(2);
const A=library(reader,evidence);
const known=new Set(fs.readdirSync(original).flatMap(n=>/^[0-9a-f]{64}\.json\.gz$/.test(n)?[n.slice(0,64)]:[]));
assert.equal(known.size,217);
const groups={},seen=new Set(),rows=[];
for(const pair of inputs){
    const sep=pair.indexOf('='),name=pair.slice(0,sep),root=pair.slice(sep+1);
    const tally=groups[name]??={files:0,removedOriginal:0,removedRepeat:0,invalidDirectory:0,
        nativePartition:0,localDirectory:0,scopedLocal:0,unscopedLocal:0,ghostDirectory:0,
        modern:0,ole:0,saveCodes:{}};
    for(const n of fs.readdirSync(root,{recursive:true}).sort()){
        if(!/\.sldprt$/i.test(n)||n.split(path.sep).includes('not-a-part'))continue;
        const raw=fs.readFileSync(path.join(root,n)),sha=hash(raw);
        if(known.has(sha)){tally.removedOriginal++;continue;}
        if(seen.has(sha)){tally.removedRepeat++;continue;}
        seen.add(sha);tally.files++;
        let v;
        try{v=A.archive(raw);}catch{tally.invalidDirectory++;continue;}
        if(!v){tally.invalidDirectory++;continue;}
        const Q=v.names.filter(n=>/(?:^|\/)LocalBodies$/i.test(n));
        const scope=Q.filter(n=>/^(?:Contents\/)?Config-\d+-FeatureBodies\/LocalBodies$/i.test(n));
        const G=v.names.filter(n=>/(?:^|\/)Config-\d+-GhostPartition$/i.test(n));
        const H=v.names.filter(n=>/^(?:Contents\/)?(?:Config-\d+-)?Partition$/i.test(n));
        tally.nativePartition+=Number(H.length>0);
        tally.ghostDirectory+=Number(G.length>0);
        tally.localDirectory+=Number(Q.length>0);
        tally.scopedLocal+=Number(scope.length>0);
        tally.unscopedLocal+=Number(Q.length>scope.length);
        tally[v.ole?'ole':'modern']++;
        tally.saveCodes[v.code]=(tally.saveCodes[v.code]??0)+1;
        rows.push({sha,cohort:name,saveCode:v.code,archive:v.ole?'ole':'indexed',
            nativePartitions:H.length,ghostPartitions:G.length,
            localStreams:Q.length,scopedLocalStreams:scope.length,oleScopes:v.compoundLocalScopes,
            header2:Boolean(v.exact('Header2')),hasDisplayDirectory:v.hasDisplayStream,
            scopedBytes:scope.map(n=>v.by.get(n).size)});
    }
}
console.log(JSON.stringify({originalExcludedHashes:known.size,groups,rows:rows.sort((a,b)=>a.sha.localeCompare(b.sha))},null,2));
