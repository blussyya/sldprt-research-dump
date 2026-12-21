 const spans=new Map(g.spans.map(s=>[s.node+':'+s.label,s])),I=g.spans.filter(s=>s.label==='node_index'),J=new Map(g.nodes.map((n,i)=>[n.index,I[i]]));
 const U=exact(1),sq=v=>dot(v,v),zero=v=>v.every(t=>!t);
 function decode(s){
  const a=x.readInt16BE(s.start);
  if(a>0){assert(s.end-s.start===2);return a-1;}
  const b=x.readInt16BE(s.start+2);assert(a<0&&b>0&&s.end-s.start===4);return b*32767-a-1;
 }
 function field(n,k,kind){
  const d=spans.get(n.index+':'+n.name+'.'+k),j=J.get(n.index);
  assert(d?.kind===kind&&d.start>=n.start&&d.end<=n.end&&x.readInt16BE(n.start)===n.type&&decode(j)===n.index);
  return d;
 }
 function ptr(n,k){const y=decode(field(n,k,'p'));assert(y===n.values[k]);return y;}
 function get(n,k){return N.get(ptr(n,k));}
 function src(n,k,len=3){
   const s=field(n,k,len===3?'v':'f'), vs=[n.values[k]].flat();
   assert(s.end-s.start===len*8&&vs.length===len);
   return vs.map((v,i)=>{const j=s.start+8*i;assert(Number.isFinite(v)&&Object.is(v,x.readDoubleBE(j))&&x.readBigUInt64BE(j)!==0xc2bc928f996e0000n);return exact(v);});
 }
 function chr(n){const s=field(n,'sense','c'),ch=String.fromCharCode(x[s.start]);assert(ch===n.values.sense&&s.end===s.start+1&&(ch==='+'||ch==='-'));return ch;}
 function power(n,d){
   let k=n.toString(2).length-d.toString(2).length;
   if(k<0?(n<<BigInt(-k))<d:n<(d<<BigInt(k)))k--;
   return k;
 }
 function signbin(n,d){
  if(!n)return null;
  const a=power(n<0n?-n:n,d);return {sign:sign(n),powers:[a,a+1]};
 }
 function distBin(n,d){if(!n)return null;const p=Math.floor(power(n,d)/2);return [p,p+1];}

 const cuts=[];
 for(const e of g.nodes.filter(n=>n.name==='EDGE'&&n.values.owner===mem[0].ptr)){
   const f=get(e,'fin'),o=get(f,'other'),primary=get(e,'curve');
   assert(f?.name==='FIN'&&o?.name==='FIN'&&ptr(o,'other')===f.index&&ptr(f,'edge')===e.index&&ptr(o,'edge')===e.index);
   assert(chr(f)==='+'&&chr(o)==='-');
   const side=[o,f].map(v=>{
     const l=get(v,'loop'),face=get(l,'face'),S0=get(face,'surface'),w=get(v,'vertex'),z=get(w,'point'),sp=get(v,'curve');
     assert(l?.name==='LOOP'&&face?.name==='FACE'&&w?.name==='VERTEX'&&z?.name==='POINT'&&
            ptr(w,'owner')===mem[0].ptr&&ptr(z,'owner')===w.index);
     const a=get(face,'shell'),b=get(face,'front_shell');
     assert([a,b].every(s=>s?.name==='SHELL'&&(ptr(s,'body')===mem[0].ptr||ptr(get(s,'region'),'body')===mem[0].ptr)));
     const seen=new Set();let cur=get(l,'fin');
     while(cur&&!seen.has(cur.index)){seen.add(cur.index);const u=get(cur,'forward');assert(ptr(cur,'loop')===l.index&&ptr(u,'backward')===cur.index);cur=u;}
     assert(cur.index===ptr(l,'fin')&&seen.has(v.index));
     let auxiliary=null;
     if(sp){
       assert(sp.name==='TRIMMED_CURVE'&&ptr(sp,'owner')===v.index);
       const curve=get(sp,'basis_curve'),uv=get(curve,'b_curve');
       assert(curve.name==='SP_CURVE'&&get(curve,'surface').index===S0.index&&uv.name==='B_CURVE');
       const T0=src(sp,'point_1'),T1=src(sp,'point_2'),t0=src(sp,'parm_1',1)[0],t1=src(sp,'parm_2',1)[0];
       assert(t0!==t1);
       auxiliary={index:sp.index,type:sp.name,basis:curve.name,sp:curve.index,uv:uv.index,
         surface:ptr(curve,'surface'),parameterOrder:sign(t1-t0),trimSense:chr(sp),basisSense:chr(curve),
         thisFINMatchesTrimPoints:[zero(subtract(src(z,'pvec'),T0)),zero(subtract(src(z,'pvec'),T1))]};
     }
     return {face:face.index,loop:l.index,fin:v.index,vertex:w.index,point:z.index,P:src(z,'pvec'),support:S0,auxiliary};
   });
   const sides=side.map(({P,support:s,...v})=>{
     const out={...v,carrier:s.name,surface:s.index};
     if(s.name==='PLANE'){
       const O=src(s,'pvec'),A=src(s,'normal');assert(!zero(A));
       out.allVerticesPlaneDistanceMetres=side.map(w=>{const d=dot(subtract(w.P,O),A);return distBin(d*d,sq(A)*U*U);});
     }else if(s.name==='CYLINDER'){
       const O=src(s,'pvec'),A=src(s,'axis'),R=src(s,'radius',1)[0];assert(!zero(A)&&R>0n);
       out.allVerticesCylinderSquaredRadialMetres2=side.map(w=>{
         const q=subtract(w.P,O),r=sq(cross(q,A))-R*R*sq(A);
         assert(r===sq(q)*sq(A)-dot(q,A)**2n-R*R*sq(A));
         return signbin(r,sq(A)*U*U);
       });
     }
     return out;
   });
   const base=primary?.name==='TRIMMED_CURVE'?get(primary,'basis_curve'):null;
   let primaryLine=null;
   if(primary?.name==='LINE'||base?.name==='LINE'){
     const ln=base??primary,P0=src(ln,'pvec'),D=src(ln,'direction');assert(!zero(D));
     primaryLine={index:ln.index,vertexDistanceMetres:side.map(q=>distBin(sq(cross(subtract(q.P,P0),D)),sq(D)*U*U))};
     if(base){
       const T=[src(primary,'point_1'),src(primary,'point_2')],p=[src(primary,'parm_1',1)[0],src(primary,'parm_2',1)[0]];
       primaryLine.trimPointsEqualFIN=side.map((v,i)=>zero(subtract(v.P,T[i])));
       primaryLine.literalParameterMatches=T.map((v,i)=>zero(v.map((w,j)=>(w-P0[j])*U-D[j]*p[i])));
       primaryLine.unitDirection=sq(D)===U*U;
     }
   }
   cuts.push({edge:e.index,primary:primary?.name??null,base:base?.name??null,sides,primaryLine});
 }
 const trims=cuts;
 const selected=trims.filter(e=>e.primary===null);
 assert(selected.length===4&&selected.every(e=>e.sides.every(q=>q.auxiliary)&&
    e.sides.some(q=>q.carrier==='B_SURFACE')&&
    e.sides.some(q=>(q.allVerticesPlaneDistanceMetres??q.allVerticesCylinderSquaredRadialMetres2??[]).every(Boolean)&&
     ['PLANE','CYLINDER'].includes(q.carrier))));
 assert(top.regions===2&&top.shells===2&&top.edges===12&&top.vertices===8&&top.roles.twoAttachedFINs===12&&
   !Object.keys(top.failures).length&&top.regionShells.every(r=>r[1]===1&&r[2][0]===1&&r[2][1]===null));

