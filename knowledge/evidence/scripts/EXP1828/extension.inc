function inspect(b,g){
 const prior=priorInspect(b,g);
 if(!prior?.rows.length)return prior?{counts:{},checks:[]}:null;
 const nodes=new Map(g.nodes.map(n=>[n.index,n])), spans=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const S=1n<<1074n,S2=S*S, M=(1n<<52n)-1n;
 const dot=(a,b)=>a.reduce((t,v,i)=>t+v*b[i],0n);
 const sub=(a,b)=>a.map((v,i)=>v-b[i]);
 const scale=(v,k)=>v.map(x=>x*k);
 const cross=(a,b)=>a.map((_,j)=>a[(j+1)%3]*b[(j+2)%3]-a[(j+2)%3]*b[(j+1)%3]);
 const sign=x=>x>0n?1:x<0n?-1:0;
 function bits(at){const q=b.readBigUInt64BE(at),e=(q>>52n)&2047n;
   assert(e!==2047n&&q!==0xc2bc928f996e0000n);return (q>>63n?-1n:1n)*((q&M)+(e?1n<<52n:0n))<<(e?e-1n:0n);}
 function source(n,k,width){
   const s=spans.get(n.index+':'+n.name+'.'+k);
   assert(s&&s.start>=n.start&&s.end<=n.end&&s.end-s.start===width);
   return s.start;
 }
 function vec(n,k){const a=source(n,k,24);return [0,8,16].map(i=>bits(a+i));}
 function rawSense(n){const i=source(n,'sense',1),c=String.fromCharCode(b[i]); assert(c===n.values.sense);return c==='+'?1:c==='-'?-1:0;}
 function surface(n){
  if(!['PLANE','CYLINDER','SPHERE','TORUS'].includes(n.name))return null;
  const plane=n.name==='PLANE',sphere=n.name==='SPHERE',torus=n.name==='TORUS';
  const a=plane?vec(n,'normal'):vec(n,'axis'),o=vec(n,sphere||torus?'centre':'pvec'),sense=rawSense(n);
  if(!sense||dot(a,a)!==S2)return null;
  const a2=torus?bits(source(n,'major_radius',8)):0n, r=plane?0n:bits(source(n,torus?'minor_radius':'radius',8));
  if(!plane&&r<=0n||torus&&a2<=r)return null;
  return p=>{
   const d=sub(p,o), h=dot(a,d), q=dot(d,d), v=sub(scale(d,S2),scale(a,h));
   let f,G;
   if(plane){f=h;G=a;}
   else if(sphere){f=q-r*r;G=d;}
   else if(!torus){f=(q-r*r)*S2-h*h;G=v;}
   else{
    const w=q+a2*a2-r*r;
    f=w*w*S2-4n*a2*a2*(q*S2-h*h);
    G=sub(scale(d,w*S2),scale(v,2n*a2*a2));
   }
   return [f,scale(G,BigInt(sense))];
  };
 }
 const counts={},checks=[];
 const add=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};
 for(const row of prior.rows){
  const n=nodes.get(row.curve),p=row.surfaceOrder.map(x=>nodes.get(x[0])),s=p.map(surface),kind=p.map(x=>x.name).join('/');
  add('qualified');
  if(s.some(x=>!x)){add('unsupported.'+kind);continue;}
  const c=rawSense(n);if(!c){add('badCurveSense');continue;}
  add('analytic.'+kind);
  const points=Array.from({length:row.count},(_,j)=>[0,8,16].map(i=>bits(row.chartRange[0]+j*24+i)));
  const at=points.map(q=>s.map(u=>u(q)));
  const pairs=[];
  for(let j=1;j<points.length;j++){
   const d=sub(points[j],points[j-1]);
   if(!dot(d,d)){add('zeroChord');continue;}
   const ends=at.slice(j-1,j+1);
   const T=ends.map(u=>cross(u[0][1],u[1][1]));
   if(T.some(v=>!dot(v,v))){add('zeroGradientCross');continue;}
   const exact=ends.every(r=>r.every(x=>x[0]===0n));
   const sig=T.map(v=>sign(dot(d,v)));
   const swapped=ends.map(u=>sign(dot(d,cross(u[1][1],u[0][1]))));
   const reverse=T.slice().reverse().map(v=>sign(dot(scale(d,-1n),v)));
   assert(swapped.every((v,i)=>v===-sig[i])&&reverse.every((v,i)=>v===-sig[1-i]));
   add((exact?'exact':'formal')+'.raw.'+sig.join(','));add((exact?'exact':'formal')+'.withIntersectionSense.'+sig.map(x=>x*c).join(','));
   pairs.push([j-1,ends.map(z=>z.map(x=>sign(x[0]))),sig]);
  }
  checks.push([n.index,kind,c,row.count,pairs]);
 }
 return {counts,checks};
}
