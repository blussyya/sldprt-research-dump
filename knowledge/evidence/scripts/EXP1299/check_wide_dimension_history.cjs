'use strict';

// Compare two known points to verified native replay states of their numeric configuration.
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib');
const [root,reader,evidence,proof]=process.argv.slice(2).map(x=>path.resolve(x));
const {hash,library}=require(path.join(evidence,'EXP1284/native_selection.cjs'));
const {delta}=require(path.join(evidence,'EXP659/delta_with_forks.cjs'));
const P=require(path.join(reader,'src/parasolid/partition'));
const X=require(path.join(reader,'src/parasolid/xt'));
const {build}=require(path.join(reader,'src/brep/native'));
const lib=library(reader,evidence);
const codec={inflate:zlib.inflateSync,inflateRaw:zlib.inflateRawSync};
const needed=new Map(),rows=[],counts={};
function bump(k,v=1){counts[k]=(counts[k]??0)+v;}
for(const [h,i,c,F,cfg,P0]of JSON.parse(fs.readFileSync(proof,'utf8'))){
    if(!needed.has(h))needed.set(h,[]);
    needed.get(h).push({h,i,c,F,cfg,P0,seen:{head:0,other:0,main:0,fork:0}});
}
function score(model,group){
    if(!model||!model.vertices.size)return null;
    const coords=[...model.vertices.values()].map(x=>x.p);
    return group.map(q=>{
        const hits=q.P0.map(a=>coords.filter(v=>Math.hypot(...v.map((e,i)=>e-a[i]))<=1e-9).length);
        const shifted=q.P0.map(a=>coords.some(v=>Math.hypot(v[0]-a[0]-1e-6,v[1]-a[1],v[2]-a[2])<=1e-9));
        return [hits,shifted];
    });
}
function add(g,s,kind){
    if(!s)return;
    bump(kind+'ReadableStates');
    for(const [j,a]of g.entries()){
        const [t,u]=s[j];
        a.seen[kind]++;
        const n=a[kind]??={any:0,both:0,unique:0,shift:0};
        n.any+=+(t[0]>0||t[1]>0);
        n.both+=+(t[0]>0&&t[1]>0);
        n.unique+=+(t[0]===1&&t[1]===1);
        n.shift+=u.filter(Boolean).length;
    }
}
function native(parsed){try{return build(parsed);}catch{return null;}}
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(root,f)),h=hash(raw);
    if(!needed.has(h))continue;
    const rs=needed.get(h);needed.delete(h);
    const archive=lib.archive(raw);
    const groups=new Map();
    for(const r of rs){
        if(!groups.has(r.cfg))groups.set(r.cfg,[]);
        groups.get(r.cfg).push(r);
    }
    for(const [cfg,g]of groups){
        const match=archive?.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+cfg+'-Partition$','i').test(n))??[];
        const name=match.length===1?match[0]:cfg===0&&match.length===0?archive?.exact('Partition'):null;
        if(!name){bump('withoutPartition',g.length);continue;}
        const data=archive.read(name);
        const sections=P.sections(data,0,codec).out;
        let baseCount=0;
        for(const [j,s]of sections.entries()){
            if(s.kind!=='partition')continue;
            const raw=Buffer.from(s.body),r=X.parse(raw,true);
            if(r.error){bump('unreadableBase');continue;}
            add(g,score(native(r),g),baseCount++===0?'head':'other');
            const history=sections[j+1];
            if(history?.kind!=='deltas')continue;
            const pending=[];
            const replay=delta(Buffer.from(history.body),{bytes:raw,parsed:r},X,(v,active)=>{
                const model=native({...r,nodes:[...active.values()]});
                const q=score(model,g);
                if(q)pending.push([v.header[4]?'fork':'main',q]);
            });
            if(replay.error||Object.keys(replay.mismatch??{}).length){
                bump('replayRejected');
                continue;
            }
            bump('replayPassed');
            for(const [kind,result]of pending)add(g,result,kind);
        }
    }
    for(const q of rs){
        const {h,i,c,F,cfg,seen,head,other,main,fork}=q;
        for(const k of ['head','other','main','fork']){
            const s=q[k];
            if(s){
                bump(k+'Rows');
                bump(k+'AnyRow',+(s.any>0));
                bump(k+'BothRow',+(s.both>0));
                bump(k+'UniqueRow',+(s.unique>0));
                bump(k+'ShiftRow',+(s.shift>0));
            }
        }
        bump('rows');
        bump('firstBothInMain',+(!head?.both&&Boolean(main?.both)));
        bump('firstBothInFork',+(!head?.both&&!main?.both&&Boolean(fork?.both)));
        rows.push({h,i,c,F,cfg,seen,head,other,main,fork});
    }
}
if(needed.size)throw Error('Missing fixture');
console.log(JSON.stringify({counts,rows:rows.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.F-b.F)}));
