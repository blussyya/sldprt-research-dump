function measure(xt,g,N,b){
 const fields=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
 const one=1n<<1074n, metre=10n**18n;
 const get=(n,k)=>fields.get(n.index+':'+n.name+'.'+k);
 function slot(n,k){
   if(!n)return {state:'notApplicable'};
   const s=get(n,k);
   if(!s||s.start===s.end)return {state:'omitted'};
   assert(s.kind==='f'&&s.end-s.start===8);
   const word=xt.readBigUInt64BE(s.start),x=xt.readDoubleBE(s.start);
   if(word===0xc2bc928f996e0000n){assert(n.values[k]===null);return {state:'literalNull'};}
   assert(Object.is(x,n.values[k])&&Number.isFinite(x));
   return {state:x===0?'zero':x<0?'negative':'positive',dyad:exact(x),word:word.toString(16).padStart(16,'0')};
 }
 function v(n,k){
   const s=get(n,k);
   assert(s.end-s.start===24&&n.values[k].length===3);
   return n.values[k].map((x,i)=>{ assert(Object.is(x,xt.readDoubleBE(s.start+8*i))&&Number.isFinite(x));return exact(x);});
 }
 const stats={},hits=[];
 const br=slot(N.get(b.ptr),'res_linear');
 const unit=slot(N.get(b.ptr),'res_size');
 const sq=x=>dot(x,x);
 function cmp(r,t,w=1n){
   assert(t>=0n&&w>0n);
   const [n,d,radius]=r;
   if(radius===undefined)return sign(n*w*w-t*t*d);
   const L=n*w*w+(radius*radius*w*w-t*t)*d;
   if(L<0n)return -1;
   return sign(L*L-4n*radius*radius*n*d*w**4n);
 }
 function bin(r){
   let min=0n,max=1n;
   while(cmp(r,max*one,metre)>0)max*=2n;
   while(max-min>1n){
     const m=(max+min)>>1n;if(cmp(r,m*one,metre)>0)min=m;else max=m;
   }
   return [Number(min),Number(max),cmp(r,max*one,metre)===0];
 }
 function push(kind,shape,e,fin,vertex,p,face,r){
   if(cmp(r,0n)===0)return;
   assert(cmp(r,0n)>0);
   const fields=[['BODY.res_linear',br],['EDGE.tolerance',slot(e,'tolerance')],['VERTEX.tolerance',slot(vertex,'tolerance')],['FACE.tolerance',slot(face,'tolerance')]];
   const values=Object.fromEntries(fields.map(([k,t])=>{
     const c=t.state==='positive'?['below','equal','above'][cmp(r,t.dyad)+1]:t.state;
     const rec=(stats[kind]??={})[k]??={};
     rec[c]=(rec[c]??0)+1;
     return [k,[c,t.word??null]];
   }));
   hits.push({kind,edge:e.index,fin:fin.index,vertex:vertex.index,point:p.index,carrier:shape.index,face:face?.index??null,
              distanceAttometres:bin(r),words:values});
 }
 for(const e of g.nodes.filter(n=>n.type===16&&n.values.owner===b.ptr)){
   const a=N.get(e.values.fin),q=N.get(a.values.other);
   assert(a.type===17&&q.type===17&&q.values.other===a.index&&a.values.edge===e.index&&q.values.edge===e.index);
   const curve=N.get(e.values.curve);
   for(const f of [a,q]){
     if(!f.values.vertex)continue;
     const V=N.get(f.values.vertex),p=N.get(V.values.point),x=v(p,'pvec');
     assert(V.type===18&&V.values.owner===b.ptr&&p.type===29&&p.values.owner===V.index);
     if(curve?.type===30&&curve.values.owner===e.index){
       const d=v(curve,'direction'),w=subtract(x,v(curve,'pvec'));
       const n=sq(cross(w,d));assert(n===sq(w)*sq(d)-dot(w,d)**2n&&sq(d)>0n);
       push('LINE',curve,e,f,V,p,null,[n,sq(d)]);
     }
     const face=N.get(N.get(f.values.loop)?.values.face),surf=N.get(face?.values.surface);
     if(surf?.type===50){
       const d=v(surf,'normal'),a=dot(subtract(x,v(surf,'pvec')),d);
       assert(sq(d)>0n);
       push('PLANE',surf,e,f,V,p,face,[a*a,sq(d)]);
     } else if(surf?.type===51){
       const d=v(surf,'axis'),a=cross(subtract(x,v(surf,'pvec')),d),radius=slot(surf,'radius');
       assert(sq(d)>0n&&radius.state==='positive');
       push('CYLINDER',surf,e,f,V,p,face,[sq(a),sq(d),radius.dyad]);
     }
   }
 }
 return {linear:br.word??br.state,bodySizeState:unit.state,stats,hits};
}
