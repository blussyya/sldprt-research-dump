'use strict';

// Count matching native vertices without writing any input coordinates.
const fs=require('node:fs'),path=require('node:path');
const {hash,library}=require('../EXP1284/native_selection.cjs');
const [root,reader,evidence,points]=process.argv.slice(2).map(q=>path.resolve(q));
const lib=library(reader,evidence);
const T=new Map(),rows=[],counts={};
const bump=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};
const dist=(a,b)=>Math.hypot(...a.map((v,i)=>v-b[i]));
for(const [h,i,c,F,cfg,P] of JSON.parse(fs.readFileSync(points,'utf8'))){
    if(!T.has(h))T.set(h,[]);
    T.get(h).push({h,i,c,F,cfg,P});
}
for(const name of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(name)||name.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(root,name)),h=hash(raw);
    if(!T.has(h))continue;
    const items=T.get(h);
    T.delete(h);
    const arc=lib.archive(raw);
    const native=arc&&lib.sourceRows({...arc,names:arc.names.filter(x=>!/-GhostPartition$/i.test(x))},
          {ids:[...new Set(items.map(q=>q.cfg).filter(x=>x!==null))]},false);
    const groups=new Map();
    for(const a of items){
        if(!groups.has(a.cfg)){
            const obj=native?.get(a.cfg);
            const b=obj&&lib.graphSections(obj,'native');
            groups.set(a.cfg,b?.M&&[...b.M.vertices.values()].map(v=>v.p));
        }
        const all=groups.get(a.cfg);
        if(!all||!all.length){bump('noReadableHead');continue;}
        bump('compared');
        const hits=a.P.map(v=>all.filter(w=>dist(v,w)<=1e-9).length);
        const alt=a.P.map(v=>all.filter(w=>dist([v[0]+1e-6,v[1],v[2]],w)<=1e-9).length);
        bump('atLeastOne',+(hits[0]>0||hits[1]>0));
        bump('both',+(hits[0]>0&&hits[1]>0));
        bump('bothUnique',+(hits[0]===1&&hits[1]===1));
        bump('shiftControl',alt.filter(Boolean).length);
        rows.push([h,a.i,a.c,a.F,a.cfg,hits,alt]);
    }
}
if(T.size)throw Error('Missing named fixture');
console.log(JSON.stringify({counts,rows:rows.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[3]-b[3])}));
