 const pin=pinned.get(h);assert(pin&&pin.group===group&&pin.cfg===cfg&&sha(bytes)===pin.expandedDigest&&d.indexOf(e)===pin.stream);
 const buf=Buffer.alloc(8), mask=(1n<<52n)-1n;
 function exact(v){
  assert(Number.isFinite(v));buf.writeDoubleBE(v);
  const b=buf.readBigUInt64BE(),u=Number((b>>52n)&2047n);
  const a=u?((b&mask)|(1n<<52n))<<BigInt(u-1):b&mask;
  return b>>63n?-a:a;
 }
 const U=exact(1),U2=U*U,sq=a=>dot(a,a);
 function dot(a,b){return a.reduce((z,x,i)=>z+x*b[i],0n);}
 const sub=(a,b)=>a.map((x,i)=>x-b[i]), sign=a=>a>0n?1:a<0n?-1:0;
 const get=(n,k)=>N.get(ptr(n,k));
 function value(n,k,m){
   const a=suffix(n,k);
   if(!a||a.end-a.start!==8*m||a.start<n.start||a.end>n.end)return null;
   const v=[n.values[k]].flat();
   if(v.length!==m||v.some(x=>!Number.isFinite(x)))return null;
   return v.map((x,i)=>{assert(Object.is(x,g.header.littleEndian?bytes.readDoubleLE(a.start+i*8):bytes.readDoubleBE(a.start+i*8)));return exact(x);});
 }
 function status(n,p,t){
   if(!n)return {state:'missing carrier'};
   const kind=n.name,z={kind,carrier:n.index};
   if(!['LINE','PLANE','CIRCLE','CYLINDER'].includes(kind))return {...z,state:'other carrier'};
   const circle=kind==='CIRCLE',rad=circle||kind==='CYLINDER',plane=kind==='PLANE';
   const O=value(n,circle?'centre':'pvec',3),A=value(n,(circle||plane)?'normal':kind==='LINE'?'direction':'axis',3);
   if(!O||!A||(!plane&&sq(A)!==U2)||!sq(A))return {...z,state:'frame withheld'};
   const P=sub(p,O),D=dot(P,A);
   let nominal,delta;
   if(plane||kind==='LINE'){
     const q=plane?D*D:sq(P)*U2-D*D, den=plane?sq(A):U2;assert(q>=0);
     nominal=sign(q);delta=sign(q-t*t*den);
   }else{
     const [R]=value(n,'radius',1)??[0n];
     if(R<=0n)return {...z,state:'radius withheld'};
     const xy=sq(P)*U2-D*D;
     assert(xy>=0);
     // Compare L - 2 R sqrt(xy) U to zero; the second term is nonnegative.
     const sep=target=>{
       const L=(circle?sq(P)*U2:xy)+(R*R-target*target)*U2;
       return L<0n?-1:sign(L*L-4n*R*R*xy*U2);
     };
     nominal=sep(0n);delta=sep(t);assert(nominal>=0);
   }
   return {...z,state:'checked',literalExact:nominal===0,pointToWholeCarrierVsPositiveVertexWord:delta,signedPlaneSide:plane?sign(D):null};
 }
 function faceAt(f,B){
   const l=get(f,'loop'),F=get(l,'face'),a=get(F,'shell'),b=get(F,'front_shell');
   if(l?.name!=='LOOP'||F?.name!=='FACE'||own(F)!==B||
      [a,b].some(s=>s?.name!=='SHELL'||(get(s,'body')??get(get(s,'region'),'body'))!==B))return null;
   const seen=new Set();let n=get(l,'fin'),found=false;
   while(n?.name==='FIN'&&!seen.has(n)&&get(n,'loop')===l){
     found ||= n===f;seen.add(n);const q=get(n,'forward');
     if(get(q,'backward')!==n||get(get(q,'other'),'vertex')!==get(n,'vertex'))return null;
     n=q;
   }
   const loops=new Set();let j=get(F,'loop');
   while(j?.name==='LOOP'&&!loops.has(j)&&get(j,'face')===F){loops.add(j);j=get(j,'next');}
   return found&&n===get(l,'fin')&&!j&&loops.has(l)?F:null;
 }
 const report=[];
 for(const w of pin.witness){
   const V=N.get(w.id),B=own(V),P=get(V,'point');
   assert(V.name==='VERTEX'&&B.index===w.owner);
   for(const [n,k,w0] of [[V,'tolerance',w.nativeWord],[B,'res_linear',w.bodyWord]]){
     const x=suffix(n,k);assert(x.start===w0[0]&&x.end===w0[1]&&w0[2]===bytes.subarray(x.start,x.end).toString('hex'));
   }
   const [state,tol]=slot(V,'tolerance');assert(state==='positive');
   const base={vertex:V.index,body:B.index,point:P?.index??null,positiveWord:w.nativeWord[2]};
   if(P?.name!=='POINT'||get(P,'owner')!==V){report.push({...base,withheld:'no owned POINT'});continue;}
   const all=g.nodes.filter(f=>f.name==='FIN'&&get(f,'vertex')===V);
   const start=get(V,'fin'),seen=new Set(),edges=new Map(),faces=new Map();
   let f=start,fail=null;
   while(f?.name==='FIN'&&!seen.has(f)){
     seen.add(f);const o=get(f,'other'),E=get(f,'edge');
     if(get(f,'vertex')!==V||o?.name!=='FIN'||get(o,'other')!==f||get(o,'edge')!==E||E?.name!=='EDGE'||own(E)!==B){fail='reciprocal chain';break;}
     const F=faceAt(f,B),G=faceAt(o,B);
     if(!F||!G){fail='incomplete owned loop pair';break;}
     faces.set(F.index,F);faces.set(G.index,G);
     edges.set(E.index,[E,ptr(f,'curve')===0&&ptr(o,'curve')===0]);
     f=get(f,'next_at_vx');
   }
   if(fail||!seen.size||(f&&f!==start)||seen.size!==all.length||all.some(k=>!seen.has(k))){
      report.push({...base,withheld:fail??'incomplete vertex FIN chain'});continue;
   }
   const p=value(P,'pvec',3),t=exact(tol);
   assert(p&&t>0n);
   report.push({...base,fins:[...seen].map(k=>k.index),
     edgeUses:[...edges].map(([id,[E,plain]])=>({edge:id,...(plain?status(get(E,'curve'),p,t):{state:'alternate FIN carrier'})})),
     faceUses:[...faces].map(([id,F])=>({face:id,...status(get(F,'surface'),p,t)}))});
 }
 out.push({h,group,cfg,code:q.code,expandedDigest:pin.expandedDigest,stream:pin.stream,report});
