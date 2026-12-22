const BITS=Buffer.alloc(8), mask=(1n<<52n)-1n;
function exact(x){
 assert(Number.isFinite(x)); BITS.writeDoubleLE(x);
 const bits=BITS.readBigUInt64LE(),e=Number((bits>>52n)&2047n);
 const n=e?((bits&mask)|(1n<<52n))<<BigInt(e-1):(bits&mask);
 return (bits>>63n)?-n:n;
}
const vec=x=>x.map(exact);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0n);
const sign=x=>x>0?1:x<0?-1:0, sense=x=>{assert(x==='+'||x==='-');return x==='+'?1:-1;};
const eq=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
const subtract=(a,b)=>a.map((x,i)=>x-b[i]);
const zero=a=>a.every(x=>x===0n);
function inspect(xt,g,t,proof){
 assert(proof.h.startsWith('d2515121')&&proof.config===0&&proof.stream===0&&proof.frame===24&&
    proof.expandedDigest==='28df11f0dcdd97ced193ccfba3b92604301ea374d090fc9da42796757882ba0d');
 const N=new Map(g.nodes.map(n=>[n.index,n])),S=new Map(g.spans.map(q=>[q.node+':'+q.label,q])),
       T=g.spans.filter(q=>q.label==='node_index'),I=new Map(g.nodes.map((n,j)=>[n.index,T[j]]));
 assert(T.length===g.nodes.length);
 function dec(s,a){
   const k=xt.readInt16BE(a);
   if(k>0)return [k-1,a+2];
   const j=xt.readInt16BE(a+2);assert(k<0&&j>0&&a+4<=s.end);return [j*32767-k-1,a+4];
 }
 function raw(n,k,kind){
   const q=S.get(n.index+':'+n.name+'.'+k),i=I.get(n.index);
   assert(q?.kind===kind&&q.start>=n.start&&q.end<=n.end&&xt.readInt16BE(n.start)===n.type,n.name+'.'+k+':'+q?.kind+' vs '+kind);
   assert.deepEqual(dec(i,i.start),[n.index,i.end]);return q;
 }
 function pointers(n,k){
   const s=raw(n,k,'p'),out=[];
   for(let j=s.start;j<s.end;){const [v,t]=dec(s,j);out.push(v);j=t;}
   assert.deepEqual(out,[n.values[k]].flat());return out;
 }
 function floats(n,k,len,kind){
  const s=raw(n,k,kind),v=[n.values[k]].flat(Infinity);
  assert(v.length===len&&s.end-s.start===8*len);
  for(let i=0;i<len;i++)assert(Object.is(v[i],xt.readDoubleBE(s.start+8*i)));
  return xt.subarray(s.start,s.end).toString('hex');
 }
 function ptr(n,k){return pointers(n,k)[0];}
 function get(n,k){return N.get(ptr(n,k));}
 const sq=a=>dot(a,a);
 function words(n,k,len,kind){const b=Buffer.from(floats(n,k,len,kind),'hex');return Array.from({length:len},(_,i)=>exact(b.readDoubleBE(i*8)));}
 function bin(num,den,exp){
   assert(num>0n&&den>0n);
   let e=num.toString(2).length-den.toString(2).length;
   if(e>=0?num<(den<<BigInt(e)):(num<<BigInt(-e))<den)e--;
   return e+exp;
 }
 const body=N.get(1),e0=N.get(5737),owner=get(e0,'owner');assert(body===owner&&ptr(e0,'curve')===5734);
 const n0=get(e0,'fin'),n1=get(n0,'other');assert(get(n1,'other')===n0);
 const fcs=[n0,n1].map(f=>get(get(f,'loop'),'face'));
 assert(fcs.length===2&&fcs[0]!==fcs[1]);
 const admitted=[];
 for(const F of fcs){
   const p=get(F,'surface'),isPlane=p.name==='PLANE';
   assert(isPlane||p.name==='SWEPT_SURF');
   const plane=isPlane?{O:words(p,'pvec',3,'v'),N:words(p,'normal',3,'v')}:null;
   if(plane)assert(!zero(plane.N));
   assert([get(F,'shell'),get(F,'front_shell')].every(a=>a?.name==='SHELL'&&(ptr(a,'body')===body.index||ptr(get(a,'region'),'body')===body.index)));
   let l=get(F,'loop');const loops=[],ls=new Set();
   while(l?.name==='LOOP'&&!ls.has(l.index)){
     assert(ptr(l,'face')===F.index);ls.add(l.index);let z=get(l,'fin');const seen=new Set(),uses=[];
     while(z?.name==='FIN'&&!seen.has(z.index)){
       seen.add(z.index);
       const other=get(z,'other'),e=get(z,'edge'),c=get(e,'curve'),f=get(z,'forward'),peer=get(get(other,'loop'),'face');
       assert(peer?.name==='FACE'&&peer!==F&&get(other,'other')===z&&ptr(other,'edge')===e.index&&ptr(e,'owner')===body.index&&
              ptr(z,'loop')===l.index&&ptr(f,'backward')===z.index&&ptr(get(f,'other'),'vertex')===ptr(z,'vertex'));
       assert([get(peer,'shell'),get(peer,'front_shell')].every(a=>a?.name==='SHELL'&&(ptr(a,'body')===body.index||ptr(get(a,'region'),'body')===body.index)));
       const finSense=[z,other].map(a=>String.fromCharCode(xt[raw(a,'sense','c').start]));
       assert(finSense.includes('+')&&finSense.includes('-')&&ptr(e,'fin')===(finSense[0]==='+'?z:other).index);
       const v=[other,z].map(a=>{
         const b=get(a,'vertex'),w=b?get(b,'point'):null;
         if(!b)return null;
         assert(b.name==='VERTEX'&&w?.name==='POINT'&&ptr(b,'owner')===body.index&&ptr(w,'owner')===b.index);
         return {vertex:b.index,point:w.index,xyz:words(w,'pvec',3,'v')};
       });
       const row={edge:e.index,fin:z.index,other:other.index,peerFace:peer.index,peerKind:get(peer,'surface')?.name??null,
                  carrier:c?.name??null,curve:c?.index??null,finSense,aux:[ptr(z,'curve'),ptr(other,'curve')],vertices:v.map(a=>a?{vertex:a.vertex,point:a.point}:null)};
       if(plane){
         row.pointsOnPlane=v.map(a=>{
           if(!a)return null;
           const q=dot(plane.N,subtract(a.xyz,plane.O));
           return q?{sign:sign(q),squaredDistancePowerOfTwoMetresSquared:bin(q*q,sq(plane.N),-2148)}:{sign:0};
         });
         if(c?.name==='LINE'){
           const X=words(c,'pvec',3,'v'),D=words(c,'direction',3,'v');assert(!zero(D));
           row.wholeLineOnPlane=dot(D,plane.N)===0n&&dot(subtract(X,plane.O),plane.N)===0n;
         }
       }
       if(!plane&&c?.name==='LINE'){
         const X=words(c,'pvec',3,'v'),D=words(c,'direction',3,'v'),A=words(p,'sweep',3,'v');
         assert(!zero(A)&&!zero(D));
         row.pointsOnLine=v.map(a=>a?zero(cross(subtract(a.xyz,X),D)):null);
         row.parallelToSweep=zero(cross(D,A));
       }
       if(!plane&&c?.name==='INTERSECTION'){
         const ordered=pointers(c,'surface');
         const ps=get(peer,'surface');
         assert(ps.name==='PLANE'&&ordered.length===2&&ordered.includes(p.index)&&ordered.includes(ps.index));
         const O=words(ps,'pvec',3,'v'),N=words(ps,'normal',3,'v');
         assert(!zero(N));
         row.limits=['start','end'].map(k=>{
           const ab=get(c,k);
           assert(ab.name==='LIMIT'&&ab.values.type==='L');
           const P=words(ab,'hvec',3,'h'),q=dot(N,subtract(P,O));
           return {limit:ab.index,planeSign:sign(q),squaredDistancePowerOfTwoMetresSquared:q?bin(q*q,sq(N),-2148):null,
                   exactSameEdgePointIndices:v.filter(a=>zero(subtract(P,a.xyz))).map(a=>a.point)};
         });
       }
       uses.push(row);z=f;
     }
     assert(z===get(l,'fin'));loops.push({loop:l.index,uses});l=get(l,'next');
   }
   assert(!l);admitted.push({face:F.index,surface:p.index,type:p.name,loops});
 }
 return {faces:admitted};
}
