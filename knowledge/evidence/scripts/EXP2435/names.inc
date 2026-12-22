 const auditNames={eligible:[],faces:F.length,definitions:0,namedAttributes:0,skipped:{},endian:g.header.littleEndian?'LE':'BE'};
 const all=N.values();
 const typed=new Set();
 for(const v of all){
   const k=N.get(v.values.identifier);
   if(v.type!==80||k?.type!==79)continue;
   const name=Array.isArray(k.values.string)?k.values.string.join(''):k.values.string;
   if(name==='FACE_ID_2001')typed.add(v.index);
 }
 auditNames.definitions=typed.size;
 for(const a of g.nodes){
   if(a.type!==81||!typed.has(a.values.definition))continue;
   const f=N.get(a.values.owner), d=N.get(a.values.definition);
   ++auditNames.namedAttributes;
   const items=a.values.fields.map(i=>N.get(i)),ints=items.filter(v=>v?.type===82);
   const key='owner='+f?.type+',integerGroups='+ints.map(v=>v.values.values.length).join('/')+',allFieldTypes='+items.map(v=>v?.type??'unresolved').join('/');
   if(f?.type!==14||ints.length!==1||ints[0].values.values.length!==2){
      auditNames.skipped[key]=(auditNames.skipped[key]??0)+1;
      continue;
   }
   const field=ints[0], values=Array.from(field.values.values);
   const p=spans.get(field.index+':INT_VALUES.values'), order=g.header.littleEndian;
   assert(p&&p.end-p.start===8&&field.start<=p.start&&p.end<=field.end);
   const read=(o)=>order?w.xt.readInt32LE(o):w.xt.readInt32BE(o);
   assert.deepEqual(values,[read(p.start),read(p.start+4)]);
   const carrier=N.get(f.values.surface);
   assert(carrier&&pointer(a,'owner')[0]===f.index&&pointer(f,'surface')[0]===carrier.index);
   auditNames.eligible.push({attribute:a.index,field:field.index,face:f.index,faceId:f.values.node_id,
       surface:carrier.index,surfaceId:carrier.values.node_id,surfaceType:carrier.name,definition:d.index,
       span:[p.start,p.end],values});
 }
 const names=auditNames;
