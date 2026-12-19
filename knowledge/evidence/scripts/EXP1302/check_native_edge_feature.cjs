'use strict';

// Test finite edges and face boundaries at independently checked dimension points.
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
for(const [h,i,c,F,cfg,P0,index]of JSON.parse(fs.readFileSync(proof,'utf8'))){
    if(!needed.has(h))needed.set(h,[]);
    needed.get(h).push({h,i,c,F,cfg,P0,index,seen:{head:0,other:0,main:0,fork:0}});
}
function score(model,group,parsed){
    if(!model||!model.vertices.size)return null;
    const coords=[...model.vertices.values()];
    const records=new Map(parsed.nodes.map(n=>[n.index,n]));
    const body=new Map(lib.bodies(parsed).map(v=>[v.ptr,v.modifier]));
    const nativeEdges=parsed.nodes.filter(n=>n.type===16);
    const xyz=i=>records.get(records.get(i)?.values.point)?.values.pvec;
    return group.map(q=>{
        const M=q.P0.map(a=>coords.filter(v=>Math.hypot(...v.p.map((e,i)=>e-a[i]))<=1e-9));
        const hits=M.map(v=>v.length);
        const shifted=q.P0.map(a=>coords.some(({p:v})=>Math.hypot(v[0]-a[0]-1e-6,v[1]-a[1],v[2]-a[2])<=1e-9));
        if(hits[0]!==1||hits[1]!==1||M[0][0].id===M[1][0].id)return [hits,shifted,null];
        const [a,b]=M.map(v=>v[0].id);
        const E=[...model.edges.values()].filter(e=>e.v?.includes(a)&&e.v.includes(b));
        const groupFaces=[];
        let sameLoop=0;
        for(const f of model.faces){
            const loops=f.loops.map(l=>new Set(l.coedges.flatMap(({edge})=>model.edges.get(edge)?.v??[])));
            const all=new Set(loops.flatMap(s=>[...s]));
            if(!all.has(a)||!all.has(b))continue;
            groupFaces.push(f.id);
            sameLoop+=loops.some(L=>L.has(a)&&L.has(b));
        }
        const owners=new Set();
        let nativeEdgeCount=0;
        const d=(p,q)=>p&&Math.hypot(...p.map((x,i)=>x-q[i]))<=1e-9;
        for(const row of nativeEdges){
            const fin=records.get(row.values.fin), other=records.get(fin?.values.other);
            const u=xyz(fin?.values.vertex),v=xyz(other?.values.vertex);
            if(!((d(u,q.P0[0])&&d(v,q.P0[1]))||(d(u,q.P0[1])&&d(v,q.P0[0]))))continue;
            const id=row.values.section_node_id??row.values.node_id;
            if(!E.some(e=>e.displayId===id))continue;
            nativeEdgeCount++;
            owners.add(body.get(row.values.owner)??null);
        }
        const [current,previous,next]=q.index;
        const ownerUnique=nativeEdgeCount===1&&owners.size===1&&!owners.has(null);
        return [hits,shifted,{edges:E.length,lines:E.filter(e=>e.curve?.type==='line').length,
            nativeEdgeCount,ownerUnique,current:ownerUnique&&owners.has(current),
            previous:ownerUnique&&owners.has(previous),next:ownerUnique&&owners.has(next),
            adjacent:ownerUnique&&(owners.has(current-1)||owners.has(current+1)),
            faces:groupFaces.length,loops:sameLoop,
            exactBits:q.P0.every((p,j)=>p.every((x,k)=>Object.is(x,M[j][0].p[k])))}];
    });
}
function add(g,s,kind){
    if(!s)return;
    bump(kind+'ReadableStates');
    for(const [j,a]of g.entries()){
        const [t,u,e]=s[j];
        a.seen[kind]++;
        const n=a[kind]??={any:0,both:0,unique:0,shift:0,distinct:0,edge:0,line:0,face:0,loop:0,bits:0,nativeEdge:0,modifier:0,current:0,previous:0,next:0,adjacent:0};
        n.any+=+(t[0]>0||t[1]>0);
        n.both+=+(t[0]>0&&t[1]>0);
        n.unique+=+(t[0]===1&&t[1]===1);
        n.shift+=u.filter(Boolean).length;
        if(e){
            n.distinct++;
            n.edge+=e.edges>0;
            n.line+=e.lines>0;
            n.face+=e.faces>0;
            n.loop+=e.loops>0;
            n.bits+=e.exactBits;
            n.nativeEdge+=e.nativeEdgeCount===1;
            n.modifier+=e.ownerUnique;
            for(const name of ['current','previous','next','adjacent'])n[name]+=e[name];
        }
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
            add(g,score(native(r),g,r),baseCount++===0?'head':'other');
            const history=sections[j+1];
            if(history?.kind!=='deltas')continue;
            const pending=[];
            const replay=delta(Buffer.from(history.body),{bytes:raw,parsed:r},X,(v,active)=>{
                const part={...r,nodes:[...active.values()]};
                const model=native(part);
                const q=score(model,g,part);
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
                for(const l of ['distinct','edge','line','face','loop','bits','nativeEdge','modifier','current','previous','next','adjacent'])bump(k+l+'Rows',+(s[l]>0));
            }
        }
        bump('rows');
        bump('firstBothInMain',+(!head?.both&&Boolean(main?.both)));
        bump('firstBothInFork',+(!head?.both&&!main?.both&&Boolean(fork?.both)));
        if(!head?.distinct&&main?.distinct){
            bump('historyOnlyDistinct');
            for(const l of ['edge','line','face','loop','bits','nativeEdge','modifier','current','previous','next','adjacent'])bump('historyOnly'+l,+(main[l]>0));
        }
        rows.push({h,i,c,F,cfg,seen,head,other,main,fork});
    }
}
if(needed.size)throw Error('Missing fixture');
console.log(JSON.stringify({counts,rows:rows.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.F-b.F)}));
