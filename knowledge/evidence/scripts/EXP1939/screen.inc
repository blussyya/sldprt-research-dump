const netRoot=path.resolve(process.argv[6]);
const Roster=JSON.parse(fs.readFileSync(MAN)).rows;
const inventory=new Set(JSON.parse(fs.readFileSync(S+'/EXP1876/inventory.json')).solids.map(r=>r.fileSHA256));
const metadataRows={}, jobs=[];
const bump=(m,k)=>m[k]=(m[k]??0)+1;
function sourceTree(root,wanted){
 const files=new Map();
 for(const fn of fs.readdirSync(root,{recursive:true})){
    if(!/\.sldprt$/i.test(fn))continue;
    const f=path.join(root,fn),id=hash(fs.readFileSync(f));
    if(wanted.has(id)&&!files.has(id))files.set(id,f);
 }
 return files;
}
const byGroup=Object.fromEntries([['original',FIX],['net',netRoot]].map(([group,root])=>
 [group,sourceTree(root,new Set(Roster.filter(r=>r.group===group).map(r=>r.h)))]));
const cohortCounts={original:{},net:{}};
function metadataInput(A,n){
 const k=A.exact(n);return k?A.read(k).toString('base64'):null;
}
for(const row of Roster){
 const f=byGroup[row.group].get(row.h), stat=cohortCounts[row.group];
 assert(f); bump(stat,'pinned');
 if(!row.native||[row.native.faces,row.native.bodies,row.native.edges,row.native.vertices].join()!=='5,1,9,6'){bump(stat,'priorRosterNotTarget');continue;}
 if(!row.sel||row.sel.selected===null){bump(stat,'noPriorSelection');continue;}
 const A=L.archive(fs.readFileSync(f));
 assert(A&&A.code===row.code);
 const cfg=row.sel.selected;
 const locals=A.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+cfg+'-FeatureBodies/LocalBodies$','i').test(n));
 const primary=A.names.filter(n=>new RegExp('^(?:Contents/)?'+(cfg===0?'(?:Config-0-)?':'Config-'+cfg+'-')+'Partition$','i').test(n));
 if(locals.length){bump(stat,'selectedScopeHasLocalBodies');continue;}
 if(primary.length!==1){bump(stat,'nonUniqueOrdinaryPrimary');continue;}
 metadataRows[row.h]={code:A.code,cmgr:metadataInput(A,'CMgr'),header:metadataInput(A,'CMgrHdr2')};
 jobs.push({row,f,primary:primary[0]});
}
const {spawnSync}=require('node:child_process');
const decoded=spawnSync('python3',['-B',path.join(S,'EXP1284/check_cmgr_rows.py'),S],{
 input:JSON.stringify(metadataRows),maxBuffer:128*1024*1024
});
assert.equal(decoded.status,0,decoded.stderr.toString());
const met=JSON.parse(decoded.stdout), rows=[], near=[], controls=[];
function counts(g,N){
 const typ={};for(const f of g.nodes.filter(n=>n.type===14))bump(typ,N.get(f.values.surface)?.name??'unresolved');
 return typ;
}
for(const job of jobs){
 const {row,f,primary}=job,stat=cohortCounts[row.group],A=L.archive(fs.readFileSync(f)),sel=L.select(A,met[row.h]);
 if(sel.selected!==row.sel.selected||!['flag','flag-and-header','header'].includes(sel.why)||
    !(sel.matching.length===1&&sel.matching[0]===sel.selected||
      sel.managerRosterAgrees&&sel.active.length===1&&sel.stamps.length===1&&sel.stamps[0]===sel.selected)){
    bump(stat,'independentSelectionRefused');continue;
 }
 const data=A.read(primary),p=P.sections(data,0,codec);
 if(p.error||p.out[0]?.kind!=='partition'){bump(stat,'primaryFramingRefused');continue;}
 const x=Buffer.from(p.out[0].body),g=X.parse(x,true);
 if(g.error||!g.terminated||g.consumed!==g.total||g.header.littleEndian){bump(stat,'nativeFramingRefused');continue;}
 const N=new Map(g.nodes.map(n=>[n.index,n])), b=L.bodies(g);
 if(b.length!==1||b[0].type!=='solid'||b[0].ambiguousMember||b[0].member!==1){
    bump(stat,'notSoleMemberOneSolid');continue;
 }
 bump(stat,'replayedSoleSelectedSolid');
 const types=counts(g,N),faces=g.nodes.filter(n=>n.type===14).length,
     edges=g.nodes.filter(n=>n.type===16).length,vertices=g.nodes.filter(n=>n.type===18).length;
 const roster={h:row.h,group:row.group,code:A.code,config:sel.selected,selectedBy:sel.why,
    stream:hash(data),expanded:hash(x),body:b[0].ptr,faces,edges,vertices,types,previousInventory:inventory.has(row.h)};
 if(faces!==5||types.PLANE!==4||types.CYLINDER!==1){
    bump(stat,'differentSurfaceRoster');near.push({...roster,refusal:'literal surface roster'});
    if(faces===3&&types.PLANE===2&&types.CYLINDER===1&&edges===2&&vertices===0)
      controls.push({...roster,refusal:'two-plane full-ring roster, not three-plane sector roster'});
    continue;
 }
 if(edges!==9||vertices!==6){near.push({...roster,refusal:'EDGE/VERTEX count'});continue;}
 bump(stat,'exactCohortShape');
 const top=topology(g,b[0],N),audit=auditRaw(x,g,N,b[0]),model=B.build(g);
 rows.push({...roster,top,audit,strictUses:wedgeUses(x,g,N,b[0]),rounding:cellWords(x,g,N,b[0]),loopKinds:model.faces.map(f=>[f.id,f.surface.type,f.loops.map(l=>l.coedges.map(e=>N.get(maps(g,N)[1].get(e.edge).values.curve)?.name))])});
}
console.log(JSON.stringify({scope:cohortCounts,eligible:rows.sort((a,b)=>a.h.localeCompare(b.h)),refusals:near.sort((a,b)=>a.h.localeCompare(b.h))}));
