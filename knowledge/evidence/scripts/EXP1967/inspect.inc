function inspect(xt,g){
 const ix=g.spans.filter(s=>s.label==='node_index');
 assert.equal(ix.length,g.nodes.length);
 const N=new Map(g.nodes.map((n,i)=>[n.index,[n,ix[i]]]));
 const S=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
 const E=new Map(g.edits.map(e=>[e.type,e.fields]));
 const counts={};
 function raw(a){
   if(a<0||a+2>xt.length)return null;
   const h=xt.readInt16BE(a);
   if(h>0)return [h-1,2];
   if(!h||a+4>xt.length)return null;
   const l=xt.readInt16BE(a+2);
   return l>0?[l*32767-h-1,4]:null;
 }
 function typed(x,d=0){
   if(!x)return false;
   const [n,j]=x,p=raw(j.start+d);
   return n.start+d>=0&&xt.readInt16BE(n.start+d)===n.type&&p?.[0]===n.index&&p[1]===j.end-j.start;
 }
 function ptr(x,k){
   if(!x)return null;
   const [n,j]=x,f=E.get(n.type)?.filter(y=>y.name===k)??[];
   if(!f.length)return null;
   assert(f.length===1&&f[0].kind==='p'&&f[0].count===1&&typed(x));
   const q=S.get(n.index+':'+n.name+'.'+k);
   assert(q?.kind==='p'&&q.start>=j.end&&q.end<=n.end);
   const p=raw(q.start);
   assert(p?.[0]===n.values[k]&&p[1]===q.end-q.start);
   return [q.start,q.end,p[0]];
 }
 const v=(x,k)=>ptr(x,k)?.[2]??null;
 const W=[...N.values()].filter(x=>x[0].type===101);
 const B=[...N.values()].filter(x=>x[0].type===12);
 const A=B.map(x=>{
   const [n,j]=x,o=v(x,'owner'),own=N.get(o);
   const members={};
   for(const f of ['next','previous']){
     const p=ptr(x,f);
     if(!p){members[f]=null;continue;}
     const [a,z,target]=p;
     const t=N.get(target),back=t?.[0].type===12?v(t,f==='next'?'previous':'next'):null;
     const sameOwner=t?.[0].type===12?v(t,'owner')===o:false;
     const cls=target===0?'literalNull':!t?'unresolved':t[0].type!==12?'otherType':
       target===n.index?'self':back!==n.index?'nonReciprocal':
       sameOwner&&typed(own)&&own[0].type===101?'reciprocalSameWorld':
       sameOwner?'reciprocalParentUnproved':'reciprocalOtherParent';
     bump(counts,cls);
     const ctrl=[-4,-2,2,4].map(d=>{
       const r=raw(a+d),match=r?.[0]===target&&r[1]===z-a;
       return [match,Boolean(match&&typed(x,d))];
     });
     assert(!ctrl.some(c=>c[1]));
     members[f]=[a,z,target,cls,t?.[0].type??null,back,ctrl];
   }
   return [n.index,o,own?.[0].type??null,members.next,members.previous];
 });
 const worldLists=W.map(x=>{
   const [n]=x,first=v(x,'body'),chain=[];
   let k=first,last=0,status='terminal';
   const seen=new Set();
   while(k){
     if(seen.has(k)){status='cycle';break;}
     const q=N.get(k);
     if(q?.[0].type!==12||!typed(q)){status='missingOrWrongBody';break;}
     if(v(q,'owner')!==n.index||v(q,'previous')!==last){status='wrongOwnerOrBacklink';break;}
     seen.add(k);chain.push(k);
     last=k;k=v(q,'next');
     if(k===null){status='undeclaredNext';break;}
   }
   if(first===null)status='undeclaredWorldHead';
   const own=B.filter(b=>v(b,'owner')===n.index).map(b=>b[0].index);
   const covered=status==='terminal'&&own.every(k=>seen.has(k))&&own.length===seen.size;
   return [n.index,first,status,chain,own.length,covered];
 });
 return {counts,bodies:A,worldLists};
}
