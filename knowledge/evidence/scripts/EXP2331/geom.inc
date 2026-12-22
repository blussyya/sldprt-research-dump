const work=Buffer.alloc(8);
function W64(x){
 if(typeof x!=='number'||!Number.isFinite(x))return null;
 work.writeDoubleBE(x);const w=work.readBigUInt64BE(),e=(w>>52n)&2047n,k=w&((1n<<52n)-1n);
 const u=e?((1n<<52n)+k)<<(e-1n):k;
 return w>>63n?-u:u;
}
const vec=x=>(Array.isArray(x)&&x.length===3&&x.every(Number.isFinite))?x.map(W64):null;
const sub=(a,b)=>a.map((x,i)=>x-b[i]),dot=(a,b)=>a.reduce((z,x,i)=>z+x*b[i],0n);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const zero=a=>a.every(x=>x===0n);
function boundary(f,N,B){
 const ref=(n,k)=>N.get(n?.values[k]);
 const s=ref(f,'surface');
 if(s?.name!=='PLANE')return ['otherSupport',null,s?.name??null];
 const O=vec(s.values.pvec),A=vec(s.values.normal);
 if(!O||!A||zero(A)||ref(s,'owner')!==f)return ['planeGuard',null,s.name];
 const used=new Set(),pts=[];let l=ref(f,'loop');
 while(l){
  if(used.has(l.index)||l.name!=='LOOP'||ref(l,'face')!==f)return ['loopGuard',null,s.name];
  used.add(l.index);const seen=new Set(),points=[];let u=ref(l,'fin');
  const root=u;
  while(u&&!seen.has(u.index)){
   const e=ref(u,'edge'),line=ref(e,'curve'),peer=ref(u,'other'),v=ref(u,'vertex'),v1=ref(peer,'vertex');
   const prev=ref(u,'backward'),next=ref(u,'forward');
   if(u.name!=='FIN'||ref(u,'loop')!==l||e?.name!=='EDGE'||ref(e,'owner')?.index!==B||
      peer?.name!=='FIN'||peer===u||ref(peer,'other')!==u||ref(peer,'edge')!==e||
      ![u,peer].includes(ref(e,'fin'))||!['+','-'].includes(u.values.sense)||
      !['+','-'].includes(peer.values.sense)||u.values.sense===peer.values.sense||
      !prev||!next||ref(prev,'forward')!==u||ref(next,'backward')!==u||
      ref(ref(next,'other'),'vertex')!==v||ref(next,'loop')!==l)
     return ['finGuard',null,s.name];
   if(line?.name!=='LINE'||ref(line,'owner')!==e||u.values.curve||peer.values.curve)return ['curveGuard',null,s.name];
   const P=ref(v,'point'),Q=ref(v1,'point');
   if(v?.name!=='VERTEX'||v1?.name!=='VERTEX'||v===v1||ref(v,'owner')?.index!==B||ref(v1,'owner')?.index!==B||
      P?.name!=='POINT'||Q?.name!=='POINT'||ref(P,'owner')!==v||ref(Q,'owner')!==v1)return ['pointGuard',null,s.name];
   const p=vec(P.values.pvec),q=vec(Q.values.pvec),d=vec(line.values.direction),o=vec(line.values.pvec);
   if(!p||!q||!d||!o||zero(d)||zero(sub(p,q))||[p,q].some(x=>dot(sub(x,O),A)!==0n||!zero(cross(sub(x,o),d))))
     return ['exactPointIncidence',null,s.name];
   points.push(p);seen.add(u.index);u=next;
  }
  if(u!==root||points.length<3||!points.slice(2).some(x=>!zero(cross(sub(points[1],points[0]),sub(x,points[0])))))
   return ['loopGuard',null,s.name];
  pts.push(...points);l=ref(l,'next');
 }
 if(!pts.length)return ['loopGuard',null,s.name];
 const low=[...pts[0]],high=[...pts[0]];
 for(const p of pts)for(let j=0;j<3;j++){if(p[j]<low[j])low[j]=p[j];if(p[j]>high[j])high[j]=p[j];}
 const d=sub(high,low),sum=low.map((x,i)=>x+high[i]);
 return ['exactOwnedLineBoundary',{sum,ss:dot(d,d)},s.name];
}
function names(nodes){
 const N=new Map(nodes.map(n=>[n.index,n])),out=new Map(),cached=new Map();
 out.widths=new Map();out.edges=new Set();
 for(const n of nodes){
  if(n.name!=='ATTRIBUTE')continue;
  const def=N.get(n.values.definition),id=N.get(def?.values.identifier),f=N.get(n.values.owner);
  const d=N.get(n.values.fields?.[2]),w=d?.values.values;
  if(def?.name!=='ATTRIB_DEF'||id?.name!=='ATT_DEF_ID'||d?.name!=='INT_VALUES'||!Array.isArray(w)||w.length<5)continue;
  const face=id.values.string==='FACE_ID_2001'&&f?.name==='FACE';
  const edge=id.values.string==='EDGE_ID_2001'&&f?.name==='EDGE';
  if(!face&&!edge)continue;
  const key=w[1]+':'+(w[2]>>>0);
  if(edge){out.edges.add(key);continue;}
  if(!out.widths.has(key))out.widths.set(key,new Set());
  out.widths.get(key).add(w.length-4);
  if(w.length!==5||w[3]!==0)continue;
  if(!cached.has(f.index)){
   const B=whichBody(f,N);
   cached.set(f.index,B===null?['bodyGuard',null,null]:boundary(f,N,B));
  }
  const k=w[1]+':'+(w[2]>>>0),q=out.get(k)??[];
  q.push([f.index,w[4],...cached.get(f.index)]);out.set(k,q);
 }
 return out;
}
