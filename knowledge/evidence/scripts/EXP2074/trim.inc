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
 const fixed=v=>v.map(a=>[a*2n,a*2n]);
 function cells(n,k,len=3){
  const s=field(n,k,len===3?'v':'f'),ans=[];
  const b=Buffer.alloc(8);
  for(let i=0;i<len;i++){
   const at=s.start+i*8,z=x.readDoubleBE(at),q=exact(z),bits=x.readBigUInt64BE(at);
   if(!q){ans.push([-1n,1n]);continue;}
   function neighbor(l){b.writeBigUInt64BE(l);return exact(b.readDoubleBE());}
   ans.push([q+neighbor(bits+(q>0n?-1n:1n)),q+neighbor(bits+(q>0n?1n:-1n))]);
  }
  return ans;
 }
 const bounds=x=>[x.reduce((a,b)=>a<b?a:b),x.reduce((a,b)=>a>b?a:b)];
 const ip=(a,b)=>bounds([a[0]*b[0],a[0]*b[1],a[1]*b[0],a[1]*b[1]]);
 const im=(a,b)=>[a[0]-b[1],a[1]-b[0]];
 const isq=a=>[a[0]<=0n&&a[1]>=0n?0n:bounds(a.map(t=>t*t))[0],bounds(a.map(t=>t*t))[1]];
 const isum=a=>a.reduce(([p,q],[r,s])=>[p+r,q+s],[0n,0n]);
 const excludes=a=>a[0]>0n||a[1]<0n;
 const ivSub=(a,b)=>a.map((q,i)=>im(q,b[i]));
 const ivCross=(a,b)=>[0,1,2].map(i=>{
   const j=(i+1)%3,k=(i+2)%3;return im(ip(a[j],b[k]),ip(a[k],b[j]));
 });
 function sqrtFloor(v){
  if(!v)return 0n;
  let hi=1n<<BigInt(Math.ceil(v.toString(2).length/2));
  while(true){const a=(hi+v/hi)>>1n;if(a>=hi)return hi;hi=a;}
 }
 function radial(n,R){
  const m=n-R*R;
  if(!m)return null;
  const a=sqrtFloor(n),hi=a*a===n?a:a+1n,b=m<0n?-m:m;
  return {sign:sign(m),absDistanceMetresPower:[power(b,(R+hi)*U),power(b,(R+a)*U)+1]};
 }
 function fixedLineCell(P,C,D){
  const cmp=([a,b],[c,d])=>sign(a*d-b*c);
  let lo=null,hi=null,nonStrictConstant=false;
  for(let i=0;i<3;i++){
   const [a,b]=P[i],p=2n*C[i],q=2n*D[i];
   if(!q){
    if(p<a||p>b)return 'empty';
    if(p===a||p===b)nonStrictConstant=true;
    continue;
   }
   const low=q>0n?[a-p,q]:[p-b,-q],high=q>0n?[b-p,q]:[p-a,-q];
   if(!lo||cmp(lo,low)<0)lo=low;
   if(!hi||cmp(hi,high)>0)hi=high;
  }
  assert(lo&&hi);
  const o=cmp(lo,hi);if(o>0)return 'empty';
  const [k,z]=[lo[0]*hi[1]+hi[0]*lo[1],2n*lo[1]*hi[1]];
  const vals=P.map(([a,b],i)=>[a*z,2n*C[i]*z+2n*D[i]*k,b*z]);
  assert(vals.every(([a,b,c])=>a<=b&&b<=c));
  const interior=vals.every(([a,b,c])=>a<b&&b<c);
  assert(interior===(o<0&&!nonStrictConstant));
  return interior?'strict witness':'closed-box witness';
 }
 function bind(e){
  const trim=get(e,'curve'),b=get(trim,'basis_curve'),f=get(e,'fin'),o=get(f,'other');
  assert(trim.name==='TRIMMED_CURVE'&&ptr(trim,'owner')===e.index&&ptr(e,'owner')===mem[0].ptr&&b);
  assert(ptr(o,'other')===f.index&&ptr(f,'edge')===e.index&&ptr(o,'edge')===e.index&&chr(f)==='+'&&chr(o)==='-');
  const order=[o,f].map(v=>{
   const l=get(v,'loop'),a=get(l,'face'),s=get(a,'surface'),w=get(v,'vertex'),z=get(w,'point');
   assert([get(a,'shell'),get(a,'front_shell')].every(s=>s?.name==='SHELL'&&
     (ptr(s,'body')===mem[0].ptr||ptr(get(s,'region'),'body')===mem[0].ptr)));
   assert(w.name==='VERTEX'&&z.name==='POINT'&&ptr(w,'owner')===mem[0].ptr&&ptr(z,'owner')===w.index);
   const seen=new Set();let w0=get(l,'fin');
   while(w0&&!seen.has(w0.index)){seen.add(w0.index);const t=get(w0,'forward');assert(ptr(w0,'loop')===l.index&&ptr(t,'backward')===w0.index);w0=t;}
   assert(w0.index===ptr(l,'fin')&&seen.has(v.index));
   return {v:w.index,fin:v.index,point:z.index,face:a.index,host:s.name,surface:s.index,P:src(z,'pvec'),B:cells(z,'pvec')};
  });
  assert(order[0].v!==order[1].v);
  const pp=[src(trim,'point_1'),src(trim,'point_2')],tt=[src(trim,'parm_1',1)[0],src(trim,'parm_2',1)[0]];
  assert(tt[0]!==tt[1]);const ord=order.map((v,i)=>zero(subtract(v.P,pp[i])));
  const C=src(b,b.name==='LINE'?'pvec':'centre');
  const base={edge:e.index,trim:trim.index,basis:b.index,type:b.name,
             auxFin:[ptr(o,'curve'),ptr(f,'curve')],trimSense:chr(trim),basisSense:chr(b),
             parameterOrder:sign(tt[1]-tt[0]),trimPointsEqualFIN:ord,
             order:order.map(({P,B,...v})=>v)};
  if(b.name==='LINE'){
   const D=src(b,'direction');assert(!zero(D));
   const test=v=>{const W=subtract(v,C);return distBin(sq(cross(W,D)),sq(D)*U*U);};
   return {...base,unitDirection:sq(D)===U*U,FINLineGap:order.map(v=>test(v.P)),trimPointLineGap:pp.map(test),
     lineRoundingCells:order.map(v=>({pointOnlyExcludes:ivCross(ivSub(v.B,fixed(C)),fixed(D)).some(excludes),
       exactFixedLineCell:fixedLineCell(v.B,C,D),
       allWordsExclude:ivCross(ivSub(v.B,cells(b,'pvec')),cells(b,'direction')).some(excludes)})),
     exactLiteralAffineParameter:pp.map((v,i)=>zero(v.map((u,j)=>(u-C[j])*U-D[j]*tt[i])))};
  }
  assert(b.name==='CIRCLE');
  const n=src(b,'normal'),a=src(b,'x_axis'),[r]=src(b,'radius',1);assert(r>0n&&!zero(n));
  const test=v=>{const w=subtract(v,C);return {plane:distBin(dot(w,n)**2n,sq(n)*U*U),
     squaredRadiusResidual:signbin(sq(w)-r*r,U*U),radialDistance:radial(sq(w),r)};};
  return {...base,orthonormal:sq(n)===U*U&&sq(a)===U*U&&dot(n,a)===0n,
    actualCircle:order.map(v=>test(v.P)),trimPointCircle:pp.map(test),
    radialRoundingCells:order.map(v=>{
      const [s]=cells(b,'radius',1);
      return {pointOnlyExcludes:excludes(im(isum(ivSub(v.B,fixed(C)).map(isq)),isq([2n*r,2n*r]))),
        allWordsExclude:excludes(im(isum(ivSub(v.B,cells(b,'centre')).map(isq)),isq(s)))};
    })};
 }
 const trims=g.nodes.filter(a=>a.type===16&&a.values.owner===mem[0].ptr).map(bind);
 const li=trims.filter(t=>t.type==='LINE'),ci=trims.filter(t=>t.type==='CIRCLE');
 assert(trims.length===12&&li.length===8&&ci.length===4);
 assert(li.filter(t=>t.unitDirection&&t.trimPointsEqualFIN.every(Boolean)&&t.exactLiteralAffineParameter.every(Boolean)&&
   t.FINLineGap.every(a=>a===null)&&t.parameterOrder===1&&t.trimSense===t.basisSense).length===4);
 assert(li.filter(t=>!t.unitDirection&&t.FINLineGap.every(Boolean)).length===4);
 assert(ci.every(t=>t.orthonormal&&t.trimPointsEqualFIN.every(Boolean)&&
   t.actualCircle.every(v=>!v.plane&&v.squaredRadiusResidual)));
 assert(top.regions===2&&top.shells===2&&top.vertices===8&&top.edges===12&&top.roles.twoAttachedFINs===12&&
   !Object.keys(top.failures).length&&top.regionShells.every(r=>r[1]===1&&r[2][0]===1&&r[2][1]===null));

