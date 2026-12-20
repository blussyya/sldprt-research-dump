function inspect(xt,g){
 const defs=g.nodes.filter(n=>n.name==='ATTRIB_DEF'),W=g.nodes.filter(n=>n.name==='WORLD');
 const I=g.spans.filter(s=>s.label==='node_index');
 assert(I.length===g.nodes.length&&!g.header.littleEndian);
 const by=new Map(g.nodes.map(n=>[n.index,n])),nodes=new Map(g.nodes.map((n,i)=>[n.index,I[i]]));
 const relevant=new Set([...defs,...W].map(n=>n.index));
 const spans=new Map(g.spans.filter(s=>relevant.has(s.node)).map(s=>[s.node+':'+s.label,s]));
 const counts={defs:defs.length,worlds:W.length},families={},spansOut=[],nodesChecked=new Set();
 function ptr(a){
   if(a<0||a+2>xt.length)return null;
   const h=xt.readInt16BE(a);
   if(h>0)return [h-1,2];
   if(!h||a+4>xt.length)return null;
   const l=xt.readInt16BE(a+2);
   return l>0?[l*32767-h-1,4]:null;
 }
 function node(n){
   if(nodesChecked.has(n.index))return;
   const i=nodes.get(n.index),k=ptr(i.start);
   assert(xt.readInt16BE(n.start)===n.type&&k&&k[0]===n.index&&k[1]===i.end-i.start);
   if(n.length!==null)assert(xt.readInt32BE(i.start-4)===n.length);
   nodesChecked.add(n.index);
 }
 function field(n,k){
   node(n);
   const s=spans.get(n.index+':'+n.name+'.'+k);
   if(!s){assert(!Object.hasOwn(n.values,k));return null;}
   const p=ptr(s.start);
   assert(s.kind==='p'&&s.start>=n.start&&s.end<=n.end&&p&&p[0]===n.values[k]&&p[1]===s.end-s.start&&s.value===p[0]);
   if(!p[0])assert(p[1]===2&&xt.readUInt16BE(s.start)===1);
   return {...s,dest:p[0]};
 }
 const N=new Map(),F=new Map(),root=[];
 const shift={slotTrials:0,slotMatches:0,contextMatches:0};
 for(const n of defs){
   N.set(n.index,field(n,'next'));
   F.set(n.index,field(n,'field_names'));
   const fields=g.edits.find(e=>e.type===n.type)?.fields??[];
   if(fields.length){
      const a=(k)=>fields.findIndex(f=>f.name===k&&f.kind==='p');
      assert((a('next')>=0)===Boolean(N.get(n.index))&&(a('field_names')>=0)===Boolean(F.get(n.index)));
      bump(families,JSON.stringify([fields.length,a('next'),a('field_names'),fields.find(f=>f.name==='legal_owners')?.count??null]));
   }
 }
 for(const n of W){
   const w=field(n,'attrib_def');
   root.push({world:n.index,root:w?.dest??null});
   bump(counts,!w?'worldWithoutRootField':w.dest?'worldWithNonzeroRoot':'worldWithLiteralNullRoot');
 }
 let origin=root.length===1&&root[0].root!==null?'world root':'unproved world frame';
 let h=origin==='world root'?root[0].root:null;
 if(!W.length&&defs.length&&defs.every(d=>N.get(d.index))&&N.size){
   const targeted=new Set([...N.values()].map(p=>p.dest).filter(Boolean));
   const heads=defs.filter(d=>!targeted.has(d.index));
   if(heads.length===1){origin='unique typed indegree-zero root without WORLD';h=heads[0].index;}
 }
 const ordered=[],seen=new Set();
 let end=h;
 while(end&&by.get(end)?.name==='ATTRIB_DEF'&&!seen.has(end)&&N.get(end)){
   seen.add(end);ordered.push(end);end=N.get(end).dest;
 }
 const admitted=ordered.length===defs.length&&end===0;
 if(defs.length)bump(counts,admitted?'complete typed traversal':end===null?'root unresolved':
       end===0?'traversal omitted definitions':seen.has(end)?'cyclic next chain':'next target or field unproved');
 function add(n,s,label){
   for(const d of [-4,-2,2,4]){
      const a=s.start+d,z=s.end+d,ip=nodes.get(n.index).start+d,k=ptr(a);
      if(a<n.start||z>n.end)continue;
      shift.slotTrials++;
      if(k&&k[0]===s.dest&&k[1]===z-a){
         shift.slotMatches++;
         const anchor=ptr(ip);
         if(n.start+d>=0&&xt.readInt16BE(n.start+d)===n.type&&anchor&&anchor[0]===n.index&&
            anchor[1]===nodes.get(n.index).end-nodes.get(n.index).start)shift.contextMatches++;
      }
   }
   spansOut.push([s.start,s.end,label,1763,'plain']);
 }
 for(const d of defs){
   const a=N.get(d.index),b=F.get(d.index);
   bump(counts,!a?'next unspecified':a.dest?'next typed '+(by.get(a.dest)?.name??'unresolved'):'next literal null');
   if(a)bump(counts,'next width '+(a.end-a.start));
   if(admitted)add(d,a,a.dest?'localAttribDef.nextInCheckedDefinitionRoster':'localAttribDef.literalNullNext');
   if(!b){bump(counts,'field_names absent');continue;}
   if(!b.dest){
      bump(counts,'field_names literal null');
      const prev=spans.get(d.index+':ATTRIB_DEF.actions'),next=spans.get(d.index+':ATTRIB_DEF.legal_owners');
      if(prev?.end===b.start&&next?.start===b.end&&prev.kind==='u'&&next.kind==='l'){
         bump(counts,'independent field_names null witness');
         add(d,b,'localAttribDef.literalNullFieldNames');
      }else bump(counts,'field_names null neighbor layout unproved');
   }else{
      const n=by.get(b.dest);
      bump(counts,'field_names target '+(n?.name??'unresolved'));
      if(n)node(n);
   }
 }

 spansOut.sort((a,b)=>a[0]-b[0]);
 assert(spansOut.every((a,i)=>i===0||spansOut[i-1][1]<=a[0]));
 return {counts,root,origin,ordered,explicitEnd:end,complete:admitted,
         effectiveSchemaShapeCounts:families,controls:shift,roles:spansOut};
}
