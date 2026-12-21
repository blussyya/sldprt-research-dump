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
 if(faces!==4||types.PLANE!==3||types.CYLINDER!==1){
    bump(stat,'differentSurfaceRoster');
    if(faces===3&&types.PLANE===2&&types.CYLINDER===1&&edges===2&&vertices===0)
      controls.push({...roster,refusal:'two-plane full-ring roster, not three-plane sector roster'});
    continue;
 }
 if(edges!==6||vertices!==4){near.push({...roster,refusal:'EDGE/VERTEX count'});continue;}
 bump(stat,'exactCohortShape');
 try{
    const M=B.build(g),[F,E,V]=maps(g,N),top=topology(g,b[0],N);
    assert(M.faces.length===4,'native face roster');
    const geometry=M.faces.map(face=>{
       const f=F.get(face.id);
       return {face:f.index,stored:face.id,surface:face.surface.type,
        loops:face.loops.map(l=>l.coedges.map(({edge,sense})=>{
          const e=E.get(edge),cv=N.get(e.values.curve),a=N.get(e.values.fin),b=N.get(a.values.other);
          const owner=[a,b].find(z=>N.get(z.values.loop)?.values.face===f.index);
          assert(owner,'same face FIN');
          return {edge:e.index,sense,curve:cv.index,curveType:cv.name,vertices:[a.values.vertex,b.values.vertex],fin:owner.index};
        }))};
    });
    const proof=sector(x,g,N,b[0],M,F,E,V,geometry,top);
    const primaryFields={
      PLANE:['pvec','normal','x_axis','sense'],CYLINDER:['pvec','axis','x_axis','radius','sense'],
      CIRCLE:['centre','normal','x_axis','radius','sense'],LINE:['pvec','direction','sense'],POINT:['pvec'],
      FACE:['surface','loop','sense'],LOOP:['face','fin','next'],
      FIN:['edge','other','curve','vertex','loop','forward','backward','sense'],
      EDGE:['owner','fin','curve'],VERTEX:['owner','point']
    };
    const literalFields=new Set(['pvec','normal','x_axis','axis','radius','centre','direction']);
    const spans=new Map(g.spans.filter(f=>f.node).map(f=>[f.node+':'+f.label,f]));
    const sig=g.nodes.filter(n=>primaryFields[n.name]).sort((a,b)=>a.index-b.index).map(n=>{
      return [n.name,n.index,primaryFields[n.name].map(k=>{
        const v=n.values[k];
        if(literalFields.has(k)){
          const f=spans.get(n.index+':'+n.name+'.'+k), expected=[v].flat();
          assert(f&&f.end-f.start===8*expected.length&&expected.every((q,i)=>Object.is(q,x.readDoubleBE(f.start+8*i))));
          return x.subarray(f.start,f.end).toString('hex');
        }
        const convert=a=>{
          if(typeof a!=='number')return a;
          const raw=Buffer.alloc(8);raw.writeDoubleBE(a);
          return raw.toString('hex');
        };
        return Array.isArray(v)?v.map(convert):convert(v);
      })];
    });
    const bnode=N.get(b[0].ptr);
    assert(!bnode.values.ref_instance&&g.nodes.filter(n=>n.name==='REGION').every(n=>!n.values.frame),'alternate placement');
    rows.push({...roster,primarySubsetSignature:hash(Buffer.from(JSON.stringify(sig))),proof});
 }catch(e){
    if(e.name!=='AssertionError')throw e;
    rows.push({...roster,refusal:e.generatedMessage?e.stack.split('\n').find(s=>s.includes('at sector')||s.includes('at verifyFace')||s.includes('at endpoints'))?.replace(/\([^()]+:(\d+):\d+\)/,'line $1').trim()??'exact guard':e.message});
 }
}
for(const group of Object.keys(cohortCounts)){
 cohortCounts[group].nearbySameSurfaces=near.filter(r=>r.group===group).length;
 cohortCounts[group].certified=rows.filter(r=>r.group===group&&r.proof?.status==='exact native half-cylinder').length;
}
console.log(JSON.stringify({scope:cohortCounts,eligible:rows.sort((a,b)=>a.h.localeCompare(b.h)),nearby:near.sort((a,b)=>a.h.localeCompare(b.h)), fullRingControls:controls.sort((a,b)=>a.h.localeCompare(b.h))}));
