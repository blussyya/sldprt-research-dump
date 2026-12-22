 const trimOwnership={},localPrecision=[];
 const readPointerWord=at=>rawP.header.littleEndian?bytes0.readInt16LE(at):bytes0.readInt16BE(at);
 function typedPointer(n,k){
   assert(n);
   const r=rawN.get(n.index);
   assert(r?.type===n.type&&r.values[k]===n.values[k]);
   const x=spans.get(r.index+':'+r.name+'.'+k);
   if(!x){assert(!Object.hasOwn(r.values,k));return [undefined,'omitted'];}
   const p=readPointerWord(x.start);
   assert(x.kind==='p'&&x.start>=r.start&&x.end<=r.end&&p&&x.end-x.start===(p>0?2:4));
   const nd=p>0?p-1:readPointerWord(x.start+2)*32767-p-1;
   assert(nd===r.values[k]);
   const target=rawN.get(nd);
   return [target,nd===0?'literalNull':target?.name??'unresolved'];
 }
 function ownedFinCurve(f){
   const [c,label]=typedPointer(f,'curve');
   if(c?.name!=='TRIMMED_CURVE'||typedPointer(c,'owner')[0]?.index!==f.index)return [label,false];
   const [q]=typedPointer(c,'basis_curve');
   if(q?.name!=='SP_CURVE')return [label,false];
   const [s]=typedPointer(q,'surface'),[b]=typedPointer(q,'b_curve');
   const [l]=typedPointer(f,'loop'),[p]=typedPointer(l,'face');
   return [label,s!==undefined&&b?.name==='B_CURVE'&&s===typedPointer(p,'surface')[0]];
 }
