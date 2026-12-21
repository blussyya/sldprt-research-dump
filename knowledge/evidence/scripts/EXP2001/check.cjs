const X0=Buffer.alloc(8),unit=1n<<1074n;
function exact(v){
 assert(Number.isFinite(v));X0.writeDoubleBE(v);
 const x=X0.readBigUInt64BE(), e=(x>>52n)&2047n,w=x&((1n<<52n)-1n),n=e?((1n<<52n)|w)<<(e-1n):w;
 return x>>63n?-n:n;
}
const vec=v=>v.map(exact),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0n);
const sub=(a,b)=>a.map((v,i)=>v-b[i]),plus=(a,b)=>a.map((v,i)=>v+b[i]),norm=a=>dot(a,a);
const cross=(a,b)=>a.map((v,i)=>a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3]);
const zero=a=>!a.some(Boolean),eq=(a,b)=>zero(sub(a,b)),sign=x=>x<0n?-1:x>0n?1:0;
const sense=x=>{assert(x==='+'||x==='-');return x==='+'?1:-1;};
const frame=(a,b)=>norm(a)===unit*unit&&norm(b)===unit*unit&&dot(a,b)===0n;
function plist(N,at,kind,next,prev=null){
 const out=[]; let q=0;
 while(at){
  const n=N.get(at);assert(n?.name===kind&&!out.includes(at)&&(!prev||n.values[prev]===q));
  out.push(at);q=at;at=n.values[next];
 }
 return out;
}
function band2(n,d){
 if(n===0n)return null;
 assert(n>0n&&d>0n);
 let e=n.toString(2).length-d.toString(2).length;
 if(e>=0?n<(d<<BigInt(e)):(n<<BigInt(-e))<d)e--;
 const k=Math.floor((e-2148)/2);return [k,k+1];
}
function sradius(x,r,scale=1074){
 // |sqrt(x)-r| is bounded with exact integer square-root intervals.
 if(x===r*r)return null;
 let u=1n<<BigInt(Math.ceil(x.toString(2).length/2));
 if(x){for(;;){const z=(u+x/u)/2n;if(z>=u)break;u=z;}}else u=0n;
 assert(u*u<=x&&(u+1n)*(u+1n)>x);
 const v=u*u===x?u:u+1n;
 const a=x>r*r?u-r:r-v,b=x>r*r?v-r:r-u;
 assert(a>=0n&&b>0n);
 const e=(n)=>n.toString(2).length-1-scale;
 return [a?e(a):null,e(b)+1];
}
function sector(G,r){
 const N=new Map(G.sourceParsed.nodes.map(n=>[n.index,n])),B=N.get(r.body);
 const get=(n,k)=>N.get(n.values[k]);
 const reg=get(B,'region'),sh=get(B,'shell'),f=get(sh,'face'),c=get(f,'surface');
 assert(B.name==='BODY'&&B.values.body_type===3&&reg.name==='REGION'&&reg.values.type==='V'&&reg.values.body===B.index);
 assert(!reg.values.next&&!reg.values.previous&&reg.values.shell===sh.index&&sh.name==='SHELL'&&sh.values.region===reg.index&&sh.values.body===B.index);
 assert(!sh.values.next&&!sh.values.edge&&!sh.values.vertex&&sh.values.front_face===f.index&&f.values.shell===sh.index&&f.values.front_shell===sh.index);
 assert(!f.values.next&&!f.values.previous&&!f.values.next_front&&!f.values.previous_front);
 assert(f.index===r.faces[0].face&&c.name==='CYLINDER');
 assert(G.faces.filter(x=>x.body===B.index).length===1);
 const points=plist(N,B.values.vertex,'VERTEX','next','previous'),edges=plist(N,B.values.edge,'EDGE','next','previous');
 assert(points.length===4&&edges.length===4);
 const bodyNodes=[...N.values()].filter(x=>x.values.owner===B.index);
 assert(bodyNodes.filter(v=>v.name==='VERTEX').every(v=>points.includes(v.index))&&bodyNodes.filter(v=>v.name==='EDGE').every(v=>edges.includes(v.index)));
 const A=vec(c.values.axis),X1=vec(c.values.x_axis),O=vec(c.values.pvec),R=exact(c.values.radius);
 const l=get(f,'loop');assert(l.name==='LOOP'&&l.values.face===f.index&&!l.values.next);
 const rows=[],fins=[];
 let k=l.values.fin;
 do{
  const a=N.get(k), o=get(a,'other'), e=get(a,'edge'), C=get(e,'curve'), t=get(a,'forward');
  assert(a.name==='FIN'&&o.name==='FIN'&&a.values.loop===l.index&&t.values.backward===a.index&&t.values.loop===l.index);
  assert(o.values.other===a.index&&o.values.edge===e.index&&!o.values.loop&&!o.values.forward&&!o.values.backward);
  assert(!a.values.curve&&!o.values.curve&&sense(a.values.sense)*sense(o.values.sense)===-1);
  assert(e.name==='EDGE'&&e.values.owner===B.index&&e.values.fin===(a.values.sense==='+'?a.index:o.index)&&C.values.owner===e.index);
  const va=get(o,'vertex'),vb=get(a,'vertex'),pa=get(va,'point'),pb=get(vb,'point');
  assert(va.name==='VERTEX'&&vb.name==='VERTEX'&&va.values.owner===B.index&&vb.values.owner===B.index&&va.index!==vb.index);
  assert(pa.name==='POINT'&&pb.name==='POINT'&&pa.values.owner===va.index&&pb.values.owner===vb.index);
  assert(get(t,'other').values.vertex===vb.index);
  const P=vec(pa.values.pvec),Q=vec(pb.values.pvec);
  const r={edge:e.index,curve:C.index,a:va.index,b:vb.index,fin:a.index,opposed:o.index,kind:C.name,P,Q,order:sense(C.values.sense)*sense(a.values.sense)};
  if(C.name==='CIRCLE'){
   const K=vec(C.values.centre),N0=vec(C.values.normal),U=vec(C.values.x_axis),R0=exact(C.values.radius);
   r.C=K;r.normal=N0;r.radius=R0;
   r.frame=frame(N0,U)&&R0>0n;
   r.axis=zero(cross(N0,A))&&zero(cross(sub(K,O),A));
   r.radiusExact=R0===R;
   r.planeSign=[P,Q].map(p=>sign(dot(sub(p,K),N0)));
   r.radiusSide=[P,Q].map(p=>sign(norm(sub(p,K))-R0*R0));
   r.distances=r.frame&&r.planeSign.every(x=>!x)?[P,Q].map(p=>sradius(norm(sub(p,K)),R0)):null;
   r.placedSectorDirection=sign(dot(A,N0))*r.order;
  }else{
   assert(C.name==='LINE');
   const K=vec(C.values.pvec),D=vec(C.values.direction);
   const ds=[P,Q].map(p=>norm(cross(sub(p,K),D)));
   r.lineNonzero=norm(D)>0n;
   r.lineDistance=ds.map(q=>q?band2(q,norm(D)):null);
   r.generator=zero(cross(D,A));
   r.lineOrientation=sign(dot(sub(Q,P),D))===r.order;
   if(r.lineNonzero&&r.generator&&!r.lineDistance.some(Boolean)&&norm(A)===unit*unit&&R>0n){
    const radial=p=>norm(cross(sub(p,O),A)),sq0=radial(P),sq1=radial(Q),rv=R*unit;
    assert(sq0===sq1);
    for(const v of [P,Q]){const p=sub(v,O);assert(radial(v)===norm(p)*norm(A)-dot(p,A)**2n);}
    r.wholeGenerator={side:sign(sq0-rv*rv),distanceMetres:sradius(sq0,rv,2148)};
   }else r.wholeGenerator=null;
  }
  rows.push(r);fins.push(a.index,o.index);k=t.index;
  assert(rows.length<=4);
 }while(k!==l.values.fin);
 assert(rows.length===4&&new Set(rows.map(v=>v.edge)).size===4&&rows.every(v=>edges.includes(v.edge)));
 assert(new Set(fins).size===8&&[...N.values()].filter(n=>n.name==='FIN'&&edges.includes(n.values.edge)).length===8);
 const circles=rows.filter(x=>x.kind==='CIRCLE'), lines=rows.filter(x=>x.kind==='LINE');
 assert(circles.length===2&&lines.length===2);
 const direction=sense(f.values.sense)*sense(c.values.sense);
 const [a,b]=circles.sort((a,b)=>sign(dot(sub(a.C,b.C),A)));
 const T=sub(b.C,a.C);
 const matched=eq(plus(a.P,T),b.Q)&&eq(plus(a.Q,T),b.P)&&a.a!==b.b&&a.b!==b.a;
 const lowerUpperDirection=a.placedSectorDirection===direction&&b.placedSectorDirection===-direction;
 const boundary=a.a!==a.b&&b.a!==b.b&&matched&&lines.every(r=>r.lineNonzero&&r.generator&&r.lineOrientation&&!r.lineDistance.some(Boolean));
 const good=frame(A,X1)&&R>0n&&a.frame&&b.frame&&a.axis&&b.axis&&a.radiusExact&&b.radiusExact&&
    a.planeSign.every(x=>!x)&&b.planeSign.every(x=>!x)&&a.radiusSide.every(x=>!x)&&b.radiusSide.every(x=>!x)&&
    dot(T,A)>0n&&boundary&&lowerUpperDirection;
 return {body:B.index,face:f.index,support:c.index,flags:{frame:frame(A,X1),matched,lowerUpperDirection,boundary},
  exact:good,edges:rows.map(({P,Q,C,normal,radius,...z})=>z)};
}
const wanted=new Map([...proof].map(([h,q])=>[h,q])),out=[];
for(const name of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(path.join(ORI,name)),h=hash(raw),q=wanted.get(h);if(!q)continue;
 wanted.delete(h); const G=graph(raw,q);
 assert(q.group==='original'&&q.sel.selected===0);
 for(const r of q.sheets){
  const b=L.bodies({nodes:G.sourceParsed.nodes}).find(n=>n.ptr===r.body);
  assert(b?.member===1&&b.type==='sheet');
  out.push({h,code:q.code,config:q.sel.selected,...sector(G,r)});
 }
}
assert(wanted.size===0&&out.length===13);
assert(out.every(r=>!r.exact&&r.edges.filter(e=>e.kind==='LINE').some(x=>x.wholeGenerator?.side===1)));
const frameControl=[[unit,0n,0n],[0n,unit,0n]];
assert(frame(...frameControl)&&sradius(unit*unit,unit)===null);
assert(JSON.stringify(sradius(4n*unit*unit,unit))===JSON.stringify([0,1]));
console.log(JSON.stringify(out));
