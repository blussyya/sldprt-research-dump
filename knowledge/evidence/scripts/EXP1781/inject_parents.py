from pathlib import Path
import sys
p=Path(sys.argv[1]).read_text()
a=""" const all=g.nodes.filter(n=>n.name==='B_SURFACE');"""
b=""" const parents=[];
 const all=g.nodes.filter(n=>n.name==='B_SURFACE');"""
assert p.count(a)==1
p=p.replace(a,b)
a="""   rows.push({surface:b.index,nurbs:n.index,data:d.index,face:directFace?own.index:null,rat,dim,"""
b="""   if(directFace){
     const candidates=[['nurbs',n,'localBSurface.nurbsSurfacePointer'],['data',d,'localBSurface.surfaceDataPointer']];
     const keys=[];
     for(const [k,c,tag] of candidates){
       const raw=pointer(b,k);
       assert(raw&&raw.value===c.index&&owned(c,b,k));
       assert((k==='nurbs'&&c.name==='NURBS_SURF')||(k==='data'&&c.name==='SURFACE_DATA'));
       const p=ptr(raw.start),w=raw.end-raw.start;
       assert(p&&p[0]===c.index&&p[1]===w&&(w===2||w===4));
       keys.push({target:c.index,type:c.name,slot:[raw.start,raw.end],role:tag,recordSpan:[c.start,c.end]});
     }
     const controls={slotTrials:0,slotMatches:0,pairTrials:0,pairMatches:0};
     for(const d of [-4,-2,2,4]){
        const m=keys.map(r=>{
           if(r.slot[0]+d<b.start||r.slot[1]+d>b.end)return null;
           const p=ptr(r.slot[0]+d);
           const yes=Boolean(p&&p[0]===r.target&&p[1]===r.slot[1]-r.slot[0]);
           controls.slotTrials++;controls.slotMatches+=Number(yes);return yes;
        });
        if(m.every(x=>x!==null)){controls.pairTrials++;controls.pairMatches+=Number(m.every(Boolean));}
     }
     parents.push({surface:b.index,face:own.index,keys,controls});
   }
   rows.push({surface:b.index,nurbs:n.index,data:d.index,face:directFace?own.index:null,rat,dim,"""
assert p.count(a)==1
p=p.replace(a,b)
a="return {counts,associations:rows,roles,effectiveSchemaCounts:schemaCounts};"
assert p.count(a)==1
print(p.replace(a,"return {counts,associations:rows,roles,effectiveSchemaCounts:schemaCounts,parents};"))
