 const audited={faces:F.length,edges:E.length,vertices:V.length,ownedAttributeTypes:{},legacy:[],faceTail:[],atoms:[]};
 for(const a of g.nodes){
   if(a.type!==81)continue;
   const o=N.get(a.values.owner),d=N.get(a.values.definition),it=N.get(d?.values.identifier);
   const own=o?.name??'unresolved';
   audited.ownedAttributeTypes[own]=(audited.ownedAttributeTypes[own]??0)+1;
   if(d?.type!==80||it?.type!==79)continue;
   const tag=Array.isArray(it.values.string)?it.values.string.join(''):it.values.string;
   if((o?.type!==14||!['FACE_ID','FACE_ID_2001'].includes(tag))&&(o?.type!==12||tag!=='ATOM_ID_2001'))continue;
   assert(pointer(a,'owner')[0]===o.index);
   const words=(i)=>{
      const v=N.get(a.values.fields[i]),s=spans.get(v?.index+':INT_VALUES.values'),r=g.header.littleEndian;
      assert(v?.type===82&&s?.kind==='d'&&s.end-s.start===v.length*4&&s.start>=v.start&&s.end<=v.end);
      assert(v.values.values.every((x,j)=>x===(r?w.xt.readInt32LE(s.start+4*j):w.xt.readInt32BE(s.start+4*j))));
      return [s.start,s.end,v.values.values];
   };
   if(o.type===12){audited.atoms.push([o.index,...words(1)]);continue;}
   const car=N.get(pointer(o,'surface')[0]);
   if(tag==='FACE_ID'){
      assert(g.header.littleEndian&&car&&a.values.fields.filter(i=>N.get(i)?.type===82).length===1);
      const [p,z,v]=words(0);
      assert(v.length===2);
      audited.legacy.push([a.index,o.index,car.index,p,z,v]);
   }else if(q.code===3400){
      assert(!g.header.littleEndian&&a.values.fields.length===4&&car);
      const [p,z,v]=words(3);
      audited.faceTail.push([a.index,o.index,car.index,p,z,v]);
   }
 }
