from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
s=s.replace(' const all=g.nodes.filter',' const codes=[];\n const all=g.nodes.filter',1)
a='   rows.push({surface:'
assert s.count(a)==1
s=s.replace(a,'''   function code(node,name){
     const p=span(node,name),df=g.edits.find(x=>x.type===node.type)?.fields.find(x=>x.name===name);
     assert(df?.kind==='u'&&df.count===1&&p?.kind==='u'&&p.end===p.start+1&&p.start>=node.start&&p.end<=node.end);
     const v=xt[p.start];
     assert(v===p.value&&v===node.values[name]);
     return [p.start,v];
   }
   const dyad=(a)=>{
     const b=xt.readBigUInt64BE(a),e=Number(b>>52n&2047n);
     assert(e!==2047);
     let m=b&0xfffffffffffffn;
     if(e)m|=1n<<52n;
     return [b>>63n?-m:m,e?e-1075:-1074];
   };
   function rank(reverse){
     const piv=[];
     for(let j=0;j<V.t.length/dim;j++){
       const i=reverse?V.t.length/dim-1-j:j;
       const r=Array.from({length:dim},(_,u)=>dyad(V.extent[0]+8*(i*dim+u)));
       if(!rat)r.push([1n,0]);
       const e=Math.min(...r.filter(x=>x[0]).map(x=>x[1]));
       let v=r.map(([m,h])=>m?m<<BigInt(h-e):0n);
       for(const [k,p] of piv)if(v[k]){
         const q=v[k];v=v.map((x,l)=>p[k]*x-q*p[l]);
       }
       const k=v.findIndex(x=>x!==0n);
       if(k>=0){piv.push([k,v]);if(piv.length===4)break;}
     }
     return piv.length-1;
   }
   const affine=rank(false);
   assert(affine===rank(true));
   const Hash=require('node:crypto').createHash('sha256');
   for(const x of items)Hash.update(String(x.extent[1]-x.extent[0])+':').update(xt.subarray(...x.extent));
   Hash.update(JSON.stringify([rat,dim,...axes.map((a,i)=>[a.p,a.nc,a.nk,a.periodic,
        scalar(n,(i?'v':'u')+'_closed','l'),n.values[(i?'v':'u')+'_knot_type']])]));
   codes.push({surface:b.index,nurbs:n.index,data:d.index,form:code(n,'surface_form'),self:code(d,'self_int'),affine,signature:Hash.digest('hex')});
'''+a)
print(s.replace('return {counts,associations:', 'return {codes,counts,associations:'))
