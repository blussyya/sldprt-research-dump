function inspect(xt,g){
 const by=new Map(g.nodes.map(n=>[n.index,n])),sp=new Map(g.spans.map(r=>[r.node+':'+r.label,r]));
 const refs=new Map(),C={},rows=[];
 for(const n of g.nodes)for(const p of n.pointers){
   if(!refs.has(p.target))refs.set(p.target,[]);
   refs.get(p.target).push([n.name,n.index,p.field]);
 }
 function span(n,k){return sp.get(n.index+':'+n.name+'.'+k);}
 function word(at){
   if(at<0||at+2>xt.length)return null;
   const r=xt.readInt16BE(at);
   if(r===0)return null;
   if(r>0)return [r-1,2];
   if(at+4>xt.length)return null;
   const q=xt.readInt16BE(at+2);
   return q>0?[q*32767-r-1,4]:null;
 }
 function ptr(n,k){
   const p=span(n,k);if(p?.kind!=='p'||p.start<n.start||p.end>n.end)return null;
   const t=word(p.start);return t&&t[0]===n.values[k]&&t[1]===p.end-p.start?p:null;
 }
 function symbol(n,k){
   const p=span(n,k);
   if(p?.kind!=='c'||p.end-p.start!==1||p.start<n.start||p.end>n.end||
      xt[p.start]!==n.values[k].charCodeAt(0))return null;
   return p;
 }
 const formKeys=['analytic_form','swept_form','spun_form','blend_form'];
 for(const n of g.nodes.filter(n=>n.name==='B_SURFACE')){
   bump(C,'surfaces');
   const ds=ptr(n,'data'),nd=ptr(n,'nurbs'),d=by.get(ds?.value),N=by.get(nd?.value);
   const f=by.get(n.values.owner),fo=f?.name==='FACE'?ptr(f,'surface'):null,own=ptr(n,'owner');
   if(d?.name!=='SURFACE_DATA'||N?.name!=='NURBS_SURF'||!own||!fo||fo.value!==n.index){
      bump(C,'typedParentRefused');continue;
   }
   const back=refs.get(d.index);
   if(back?.length!==1||back[0][1]!==n.index||back[0][2]!=='data'){
      bump(C,'otherDataUse');continue;
   }
   const forms=[];
   for(const k of formKeys){
      const p=ptr(d,k),s=symbol(d,k+'_type'),v=p?.value;
      if(!p||!s){bump(C,k+'.absentOrMismatch');continue;}
      const target=v?by.get(v)?.name??'unresolved':'literalNull';
      bump(C,k+'.'+target);bump(C,k+'.typeOctet.'+xt[s.start]);
      const q=[];for(const dx of [-4,-2,2,4]){
         const a=p.start+dx,b=s.start+dx;if(a<d.start||a+p.end-p.start>d.end||b<d.start||b>=d.end)continue;
         const x=word(a);q.push([dx,Boolean(x&&x[0]===v&&x[1]===p.end-p.start),xt[b]===xt[s.start]]);
      }
      if(!v)assert(p.end-p.start===2&&xt.readUInt16BE(p.start)===1);
      forms.push([k,p.start,p.end,xt[s.start],target,q,s.start]);
   }
   rows.push({surface:n.index, data:d.index, face:f.index, forms});
 }
 return C.surfaces?{counts:C,rows}:null;
}
