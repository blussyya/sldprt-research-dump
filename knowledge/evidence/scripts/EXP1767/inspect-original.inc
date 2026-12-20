function inspect(xt,g){
 const by=new Map(g.nodes.map(n=>[n.index,n])),spans=new Map(g.spans.map(r=>[r.node+':'+r.label,r]));
 const refs=new Map(),roles=[],associations=[],counts={};
 for(const n of g.nodes)for(const p of n.pointers){
   if(!refs.has(p.target))refs.set(p.target,[]);
   refs.get(p.target).push([n.name,n.index,p.field]);
 }
 function span(n,k){return spans.get(n.index+':'+n.name+'.'+k);}
 function ptr(at){
   if(at<0||at+2>xt.length)return null;
   const r=xt.readInt16BE(at);
   if(r===0)return null;
   if(r>0)return [r-1,2];
   if(at+4>xt.length)return null;
   const q=xt.readInt16BE(at+2);
   return q>0?[q*32767-r-1,4]:null;
 }
 function checked(n,k){
   const s=span(n,k),v=n.values[k];
   if(s?.kind!=='p'||s.start<n.start||s.end>n.end)return null;
   const p=ptr(s.start);
   return p&&p[0]===v&&p[1]===s.end-s.start?s:null;
 }
 function ar(a,field,type,element,kind,w){
   const p=checked(a,field),n=by.get(p?.value),s=n&&span(n,element),l=n?.length;
   if(n?.name!==type||s?.kind!==kind||!Number.isInteger(l)||l<1||s.end-s.start!==w*l||s.end!==n.end)
      return null;
   if(!n.values[element]?.every((v,i)=>{
      const at=s.start+i*w,u=w===8?xt.readDoubleBE(at):xt.readInt16BE(at);
      const rawNull=w===8?-3.14158e13:-32764;
      return Object.is(v,u)||(v===null&&u===rawNull);
   }))return null;
   return {p,node:n,value:n.values[element],incoming:refs.get(n.index)?.length};
 }
 const allB=g.nodes.filter(n=>n.name==='B_CURVE');
 for(const n of allB){
   bump(counts,'curves');
   const u=checked(n,'nurbs'),d=checked(n,'data'),a=by.get(u?.value),b=by.get(d?.value);
   if(a?.name!=='NURBS_CURVE'||b?.name!=='CURVE_DATA'){bump(counts,'typedChildrenRefused');continue;}
   const r=refs.get(a.index),t=refs.get(b.index);
   if(r?.length!==1||t?.length!==1||r[0][1]!==n.index||r[0][2]!=='nurbs'||t[0][1]!==n.index||t[0][2]!=='data'){bump(counts,'childOwnershipRefused');continue;}
   const [cv,m,k]=[ar(a,'bspline_vertices','BSPLINE_VERTICES','vertices','f',8),ar(a,'knot_mult','KNOT_MULT','mult','n',2),ar(a,'knots','KNOT_SET','knots','f',8)];
   const {n_knots:nk,n_vertices:nv,vertex_dim:dm,degree:p,periodic,closed,rational}=a.values;
   if(!cv||!m||!k||!Number.isInteger(nk)||!Number.isInteger(nv)||!Number.isInteger(dm)||
      cv.node.length!==nv*dm||m.node.length!==k.node.length||m.node.length<nk||nk<1||
      !m.value.slice(nk).every(x=>x===0)||!k.value.slice(nk).every(x=>x===0||x===null)){
      bump(counts,'arrayShapeRefused');continue;
   }
   const coreMult=m.value.slice(0,nk),coreKnots=k.value.slice(0,nk);
   const ordinary=coreMult.every(x=>Number.isInteger(x)&&x>0)&&coreKnots.every((x,i)=>Number.isFinite(x)&&(!i||x>coreKnots[i-1]));
   if(ordinary)bump(counts,'strictPositiveCore');
   const expanded=ordinary?coreMult.reduce((t,q)=>t+q,0):null;
   bump(counts,expanded===nv+p+1?'literalExpandedCount':'otherExpandedCount');
   bump(counts,rational?'rational':'notRational');bump(counts,periodic?'periodic':'notPeriodic');
   const A=checked(b,'analytic_form');
   if(!A||A.value!==0) {bump(counts,'analyticSlotRefused');continue;}
   const safe=xt.readUInt16BE(A.start)===1&&A.end===A.start+2;
   if(!safe) {bump(counts,'nonshortAnalyticNull');continue;}
   const w=[cv.p,m.p,k.p,A], arables=[cv,m,k];
   const rangeRows=[];
   for(const [i,s] of w.entries()){
     const label=['localNurbsCurve.controlArrayPointer','localNurbsCurve.knotMultiplicityArrayPointer','localNurbsCurve.knotArrayPointer','localCurveData.literalNullAnalyticFormPointer'][i];
     rangeRows.push([s.start,s.end,label]);
     if(i<3){
       bump(counts,arables[i].incoming===1?'uniqueArrayPointer':'sharedArrayPointer');
       const n0=arables[i].node;if(n0.length>0)bump(counts,'knownArrayTarget');
     }
     for(const sh of [-4,-2,2,4]){
        if(s.start+sh<0||s.end+sh>xt.length)continue;
        const q=ptr(s.start+sh);bump(counts,'slotShiftTrials');
        if(q?.[0]===s.value&&q[1]===s.end-s.start)bump(counts,'slotShiftMatches');
     }
   }
   for(const sh of [-4,-2,2,4]){
      bump(counts,'typedTripleShiftTrials');
      if(w.slice(0,3).every(s=>{const q=ptr(s.start+sh);return q?.[0]===s.value&&q[1]===s.end-s.start;}))
         bump(counts,'typedTripleShiftMatches');
   }
   roles.push(...rangeRows);
   function scalarSlot(z,name){
       const raw=span(z,name),v=z.values[name];
       assert(raw&&raw.kind==='u'&&raw.end===raw.start+1&&xt[raw.start]===v);
       return [raw.start,v];
   }
   const codes=[scalarSlot(a,'knot_type'),scalarSlot(a,'curve_form'),scalarSlot(b,'self_int')];
   const at=k.node.end-k.node.length*8;
   function dyadic(raw){
       const exp=Number((raw>>52n)&2047n),f=raw&((1n<<52n)-1n);
       assert(exp!==2047);
       const n=(f+(exp?1n<<52n:0n))*((raw>>63n)?-1n:1n);
       return [n,exp?exp-1023-52:-1074];
   }
   const word=Array.from({length:nk},(_,i)=>xt.readBigUInt64BE(at+8*i)),D=word.map(dyadic);
   const min=Math.min(...D.map(x=>x[1])),v=D.map(([n,e])=>n<<BigInt(e-min));
   const diffs=v.slice(1).map((n,i)=>n-v[i]), uniform=!!diffs.length&&diffs.every(n=>n===diffs[0]);
   const clamped=coreMult[0]===p+1&&coreMult.at(-1)===p+1;
   const inner=coreMult.slice(1,-1);
   function steps(w){
       const neg=(w>>63n)!==0n;
       if(w===0n||w===0x8000000000000000n)return [0x8000000000000001n,1n];
       return neg?[w+1n,w-1n]:[w-1n,w+1n];
   }
   function roundedUnitGrid(){
       if(nk<2)return false;
       const Q=BigInt(nk-1),first=D[0],last=D.at(-1);
       return word.every((w,i)=>{
          if(!i||i===nk-1)return true;
          const [lo,hi]=steps(w),I=BigInt(i);
          const E=[first,last,D[i],dyadic(lo),dyadic(hi)];
          const bit0=Math.min(...E.map(x=>x[1]));
          const [a,b,z,x,y]=E.map(([n,e])=>n<<BigInt(e-bit0));
          const t=2n*((Q-I)*a+I*b),l=Q*(x+z),h=Q*(y+z);
          return l<t&&t<h||(t===l||t===h)&&!(w&1n);
       });
   }
   const facts=[ordinary,clamped,uniform,inner.every(n=>n===1),inner.every(n=>n===p),
               nk===2,coreMult.every(n=>n===1),cv.node.length===dm*(p+1),roundedUnitGrid()];
   associations.push([n.index,a.index,b.index,nk,nv,dm,p,Number(Boolean(periodic)),Number(Boolean(closed)),Number(Boolean(rational)),codes,facts]);
 }
 return {counts,roles:roles.sort((a,b)=>a[0]-b[0]),associations};
}
