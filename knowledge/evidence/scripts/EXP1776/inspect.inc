function inspect(xt,g){
 const N=new Map(g.nodes.map(n=>[n.index,n]));
 const S=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const I=g.spans.filter(s=>s.label==='node_index');
 const J=new Map(g.nodes.map((n,i)=>[n.index,I[i]]));
 const refs=new Map(),checked=new Set(),rows=[],roles=[],counts={},schemaCounts={};
 assert(I.length===g.nodes.length&&!g.header.littleEndian);
 const emit=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};
 for(const n of g.nodes)for(const p of n.pointers){
   if(!refs.has(p.target))refs.set(p.target,[]);
   refs.get(p.target).push([n.index,p.field]);
 }
 const span=(n,k)=>n&&S.get(n.index+':'+n.name+'.'+k);
 function ptr(a){
   if(a<0||a+2>xt.length)return null;
   const b=xt.readInt16BE(a);
   if(b>0)return [b-1,2];
   if(!b||a+4>xt.length)return null;
   const c=xt.readInt16BE(a+2);return c>0?[c*32767-b-1,4]:null;
 }
 function rawNode(n){
   if(checked.has(n.index))return;
   const i=J.get(n.index),p=ptr(i.start);
   assert(p&&p[0]===n.index&&p[1]===i.end-i.start&&xt.readInt16BE(n.start)===n.type);
   if(n.length!==null)assert(xt.readInt32BE(i.start-4)===n.length);
   checked.add(n.index);
 }
 function pointer(n,k){
   if(!n)return null;
   rawNode(n);
   const s=span(n,k);
   if(s?.kind!=='p'||s.start<n.start||s.end>n.end)return null;
   const p=ptr(s.start);
   if(!p||p[0]!==n.values[k]||p[1]!==s.end-s.start||p[0]!==s.value)return null;
   return s;
 }
 function scalar(n,k,kind){
   const s=span(n,k);
   const width={n:2,d:4,l:1}[kind];
   if(s?.kind!==kind||s.end-s.start!==width)return null;
   const x=width===1?xt[s.start]:width===2?xt.readInt16BE(s.start):xt.readInt32BE(s.start);
   const v=n.values[k];
   assert(kind==='l'?(x===0||x===1)&&Boolean(x)===v:x===v);
   return kind==='l'?Boolean(x):x;
 }
 function owned(target,owner,field){
   const a=refs.get(target.index);
   return a?.length===1&&a[0][0]===owner.index&&a[0][1]===field;
 }
 function array(n,k,type,field,kind){
   const p=pointer(n,k),t=N.get(p?.value);
   if(t?.name!==type)return null;
   rawNode(t);
   const ss=span(t,field),width=kind==='f'?8:2;
   const v=t.values[field];
   if(ss?.kind!==kind||ss.end!==t.end||!Number.isInteger(t.length)||t.length<1||
        ss.end-ss.start!==width*t.length||v?.length!==t.length)return null;
   assert(v.every((x,i)=>{
      const a=ss.start+width*i,u=width===8?xt.readDoubleBE(a):xt.readInt16BE(a);
      return Object.is(x,u)||(x===null&&u===(width===8?-3.14158e13:-32764));
   }));
   return {p,t,v,extent:[ss.start,ss.end],owned:owned(t,n,k)};
 }
 const all=g.nodes.filter(n=>n.name==='B_SURFACE');
 emit('NURBS_SURF census',g.nodes.filter(n=>n.name==='NURBS_SURF').length);
 for(const b of all){
   emit('B_SURFACE census');
   const d=N.get(pointer(b,'data')?.value),n=N.get(pointer(b,'nurbs')?.value);
   if(d?.name!=='SURFACE_DATA'||n?.name!=='NURBS_SURF'){emit('typed child refusal');continue;}
   rawNode(d);
   if(!owned(d,b,'data')||!owned(n,b,'nurbs')){emit('shared or ambiguous B_SURFACE children');continue;}
   const dec=g.edits.find(p=>p.type===n.type);
   const sk=JSON.stringify([dec?.declared??null,dec?.ops??null,dec?.fields.length??null]);
   bump(schemaCounts,sk);
   const rat=scalar(n,'rational','l'),dim=scalar(n,'vertex_dim','n');
   if(rat===null||dim!==(rat?4:3)){emit('vertex layout refused');continue;}
   const V=array(n,'bspline_vertices','BSPLINE_VERTICES','vertices','f');
   if(!V){emit('unproved control array');continue;}
   const axes=[];
   for(const a of ['u','v']){
     const p=scalar(n,a+'_degree','n'),nc=scalar(n,'n_'+a+'_vertices','d'),nk=scalar(n,'n_'+a+'_knots','d'),
           periodic=scalar(n,a+'_periodic','l');
     const M=array(n,a+'_knot_mult','KNOT_MULT','mult','n'),K=array(n,a+'_knots','KNOT_SET','knots','f');
     if(!Number.isInteger(p)||!Number.isInteger(nc)||!Number.isInteger(nk)||periodic===null||
          !(0<p&&p<nc&&nk>1)||!M||!K||M.t.length!==K.t.length||nk>K.t.length){
        emit(a+' typed arrays or declared extent refused');break;
     }
     const cv=K.v.slice(0,nk),mv=M.v.slice(0,nk);
     if(!cv.every((x,i)=>Number.isFinite(x)&&(!i||x>cv[i-1]))||
          !mv.every(x=>Number.isInteger(x)&&x>0&&x<=p+1)){
        emit(a+' nonordinary declared core refused');break;
     }
     const total=mv.reduce((a,b)=>a+b,0);
     if(total!==nc+p+1){emit(a+' expanded count refused');break;}
     const tail=K.v.length-nk;
     if(!M.v.slice(nk).every(x=>x===0)||!K.v.slice(nk).every(x=>x===0||x===null)){
         emit(a+' nonzero spare tails refused');break;
     }
     axes.push({M,K,periodic,p,nc,nk,total,tail});
   }
   if(axes.length!==2)continue;
   if(!Number.isSafeInteger(axes[0].nc*axes[1].nc*dim)||
      V.t.length!==axes[0].nc*axes[1].nc*dim||!V.v.every(Number.isFinite)||
      (rat&&!V.v.every((x,i)=>i%dim!==dim-1||x>0))){emit('control count or weights refused');continue;}
   const items=[V,axes[0].M,axes[1].M,axes[0].K,axes[1].K],distinct=new Set(items.map(z=>z.t.index));
   if(distinct.size!==5||items.some(z=>!z.owned)){emit('shared or ambiguous array roots');continue;}
   const names=['controlArrayPointer','uKnotMultiplicityArrayPointer','vKnotMultiplicityArrayPointer','uKnotArrayPointer','vKnotArrayPointer'];
   const scope=[];
   for(const [j,x] of items.entries()){
      const a=x.p.start,z=x.p.end;
      assert(z-a===2||z-a===4);
      roles.push([a,z,'localNurbsSurface.'+names[j],1776,'plain']);
      scope.push({ptr:[a,z],target:x.t.index,extent:x.extent,count:x.t.length});
      emit('short or long '+names[j]+' '+(z-a));
      for(const step of [-4,-2,2,4]){
          if(a+step<n.start||z+step>n.end)continue;
          const p=ptr(a+step);
          emit('individual shifted slot trials');
          if(p&&p[0]===x.t.index&&p[1]===z-a)emit('individual shifted slot matches');
      }
   }
   for(const step of [-4,-2,2,4]){
      if(items.some(x=>x.p.start+step<n.start||x.p.end+step>n.end))continue;
      const passes=items.map(x=>{const p=ptr(x.p.start+step);return p&&p[0]===x.t.index&&p[1]===x.p.end-x.p.start;});
      emit('shift trial');
      if(passes.every(Boolean))emit('shifted complete sequence');
      emit('shifted individual equal slots',passes.filter(Boolean).length);
   }
   const own=N.get(pointer(b,'owner')?.value);
   const directFace=own?.name==='FACE'&&pointer(own,'surface')?.value===b.index;
   emit(directFace?'direct FACE owner':'no direct FACE backlink');
   emit(rat?'rational positive weights':'nonrational');
   for(const [i,a] of axes.entries()){
       if(a.periodic)emit(i?'periodic V':'periodic U');
       if(a.tail)emit(i?'spare V rows':'spare U rows',a.tail);
   }
   rows.push({surface:b.index,nurbs:n.index,data:d.index,face:directFace?own.index:null,rat,dim,
              axes:axes.map(({M,K,...a})=>a),scope});
 }
 roles.sort((a,b)=>a[0]-b[0]);
 assert(roles.every((a,i)=>i===0||roles[i-1][1]<=a[0]));
 return {counts,associations:rows,roles,effectiveSchemaCounts:schemaCounts};
}
