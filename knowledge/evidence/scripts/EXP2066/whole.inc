function checkProfiles(bytes,g,N,body,q,E){
 const sp=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s])), U=exact(1);
 function span(n,k){const s=sp.get(n.index+':'+n.name+'.'+k);assert(s&&s.start>=n.start&&s.end<=n.end);return s;}
 function ptr(n,k){
  const s=span(n,k);assert(s.kind==='p');
  const a=bytes.readInt16BE(s.start),v=a>0?a-1:bytes.readInt16BE(s.start+2)*32767-a-1;
  assert(a!==0&&s.end-s.start===(a>0?2:4)&&v===n.values[k]);return v;
 }
 const get=(n,k)=>N.get(ptr(n,k));
 function words(n,k){
  const s=span(n,k),v=[n.values[k]].flat();assert(s.end-s.start===v.length*8);
  return v.map((x,i)=>{assert(Number.isFinite(x)&&Object.is(x,bytes.readDoubleBE(s.start+i*8)));return exact(x);});
 }
 function integer(n,k,w){
  const s=span(n,k),v=[n.values[k]].flat();assert(s.end-s.start===v.length*w);
  for(let i=0;i<v.length;i++){
   const a=s.start+w*i,r=w===1?bytes[a]:w===2?bytes.readInt16BE(a):bytes.readInt32BE(a);
   assert(typeof v[i]==='boolean'?r===(v[i]?1:0):r===v[i]);
  }
  return n.values[k];
 }
 const sq=x=>dot(x,x), zero=x=>!x.some(Boolean);
 function senseWord(n){
  const a=span(n,'sense'),ch=String.fromCharCode(bytes[a.start]);
  assert(a.kind==='c'&&a.end===a.start+1&&ch===n.values.sense&&(ch==='+'||ch==='-'));
  return ch==='+'?1:-1;
 }
 function power(n,d){
  let k=n.toString(2).length-d.toString(2).length;
  if(k>=0?n<(d<<BigInt(k)):(n<<BigInt(-k))<d)k--;
  return k;
 }
 function bins(dotValue,normal){
  if(!dotValue)return null;
  const k=Math.floor((power(dotValue*dotValue,sq(normal))-2148)/2);
  return [k,k+1];
 }
 function profile(c){
  if(c?.name!=='B_CURVE')return null;
  const n=get(c,'nurbs'),v=get(n,'bspline_vertices'),k=get(n,'knots'),m=get(n,'knot_mult');
  assert(n.name==='NURBS_CURVE'&&v.type===45&&k.type===128&&m.type===127);
  const p=integer(n,'degree',2),d=integer(n,'vertex_dim',2),nc=integer(n,'n_vertices',4),nk=integer(n,'n_knots',4);
  const periodic=integer(n,'periodic',1),rational=integer(n,'rational',1),K=words(k,'knots'),M=integer(m,'mult',2),P=words(v,'vertices');
  if(p<1||nc<=p||d!==(rational?4:3)||nc*d!==P.length||nk<2||nk>K.length||K.length!==M.length)return null;
  assert(K.slice(nk).every(v=>v===0n)&&M.slice(nk).every(v=>v===0));
  assert(K.slice(1,nk).every((v,i)=>v>K[i])&&M.slice(0,nk).every(v=>v>0&&v<=p+1));
  const ext=K.slice(0,nk).flatMap((v,i)=>Array(M[i]).fill(v)),H=[];
  if(ext.length!==p+nc+1||ext[p]>=ext[nc])return null;
  for(let i=0;i<P.length;i+=d){
   const h=P.slice(i,i+d);if(!rational)h.push(U);
   assert(h[3]>0n);
   H.push(h);
  }
  return {p,ext,H,periodic,rational,curve:c.index,nurbs:n.index};
 }
 function layout(a,b,D,rev){
  if(!a||!b||a.periodic||b.periodic||a.p!==b.p||a.ext.length!==b.ext.length||a.H.length!==b.H.length)return null;
  const K=rev?b.ext.slice().reverse().map(x=>b.ext[0]+b.ext.at(-1)-x):b.ext;
  if(!a.ext.every((v,i)=>v===K[i]))return null;
  const Q=rev?b.H.slice().reverse():b.H;
  const B=a.H[0][3],C=Q[0][3];
  if(!a.H.every((v,i)=>v[3]*C===Q[i][3]*B))return null;
  const diff=a.H.map((p,i)=>p.slice(0,3).map((v,j)=>v*Q[i][3]-p[3]*Q[i][j]));
  const den=a.H.map((p,i)=>p[3]*Q[i][3]);
  const axial=diff.every(v=>zero(cross(v,D)));
  const constant=axial&&diff.every((p,i)=>p.every((v,j)=>v*den[0]===diff[0][j]*den[i]));
  return {projectedControlIdentity:axial,constantAxialTranslation:constant,
    zeroTranslation:constant&&zero(diff[0]),sameLiteralCurve:a.curve===b.curve};
 }
 function onPlane(mark,P){
  const d=dot(subtract(P,mark.O),mark.N);
  return {sign:sign(d),distanceMetres:bins(d,mark.N)};
 }
 function trace(f){
  const l=get(f,'loop'),face=get(l,'face'),support=get(face,'surface');
  assert(l.type===15&&face.type===14&&[get(face,'shell'),get(face,'front_shell')].every(s=>s.type===13&&
    (ptr(s,'body')===body.ptr||ptr(get(s,'region'),'body')===body.ptr)));
  const seen=new Set();let cur=get(l,'fin');
  while(cur?.type===17&&!seen.has(cur.index)){
   seen.add(cur.index);const z=get(cur,'forward');assert(z.type===17&&ptr(cur,'loop')===l.index&&ptr(z,'backward')===cur.index);cur=z;
  }
  assert(cur.index===ptr(l,'fin')&&seen.has(f.index));
  return {face,support};
 }
 function vertex(f){
  const v=get(f,'vertex'),p=get(v,'point');assert(v.type===18&&p.type===29&&ptr(v,'owner')===body.ptr&&ptr(p,'owner')===v.index);
  return {v:v.index,p:p.index,xyz:words(p,'pvec')};
 }
 const rows=[];
 for(const r of q.prior){
  const e=E.get(r.edge),cv=get(e,'curve'),f=get(e,'fin'),o=get(f,'other');
  assert(e.type===16&&cv.name==='B_CURVE'&&cv.values.node_id===r.basis&&ptr(e,'owner')===body.ptr&&
   f.type===17&&o.type===17&&ptr(o,'other')===f.index&&ptr(f,'edge')===e.index&&ptr(o,'edge')===e.index);
  const side=[f,o].map(trace),i=side.findIndex(x=>x.support.name==='PLANE');
  const pl=side[i].support,swept=side[1-i].support,section=get(swept,'section'),D=words(swept,'sweep');
  assert(i>=0&&swept.name==='SWEPT_SURF'&&!zero(D));
  const [scale]=words(swept,'scale');assert(scale!==0n);
  assert(side.every((z,j)=>r.finiteIdentitySupports.some(v=>v.type===z.support.name&&v.face===z.face.values.node_id&&v.surface===z.support.values.node_id&&v.fin===[f,o][j].index)));
  const O=words(pl,'pvec'), N0=words(pl,'normal');assert(!zero(N0));
  const vv=[o,f].map(vertex);assert(vv[0].v!==vv[1].v);
  const a=profile(cv),b=profile(section);
  const profiles=[layout(a,b,D,false),layout(a,b,D,true)];
  const auxNull=[f,o].every(a=>ptr(a,'curve')===0);
  assert(senseWord(f)===1&&senseWord(o)===-1&&senseWord(cv)===r.rawParameterSign);
  const endpointsClamped=a.ext.slice(0,a.p+1).every(t=>t===a.ext[0])&&
                        a.ext.slice(-a.p-1).every(t=>t===a.ext.at(-1));
  let rawEndpointMatches=null;
  if(endpointsClamped){
   const endpoints=[a.H[0],a.H.at(-1)];
   if(r.rawParameterSign===-1)endpoints.reverse();
   rawEndpointMatches=endpoints.map((w,j)=>w.slice(0,3).every((u,k)=>u*U===vv[j].xyz[k]*w[3]));
   assert(rawEndpointMatches.every((v,j)=>v===(r.edgeVertexDistanceSquared[j][0]===0)));
  }
  assert(a.H.every(v=>v[3]===U));
  const planeCoeffs=a.H.map(v=>dot(subtract(v.slice(0,3),O),N0));
  const exactPlane=planeCoeffs.every(v=>v===0n);
  assert(exactPlane===r.finiteIdentitySupports.find(k=>k.type==='PLANE').exact);
  const csign=planeCoeffs.map(sign), C=subtract(a.H.at(-1).slice(0,3),a.H[0].slice(0,3));
  const curveProgress=a.H.slice(1).map((v,j)=>sign(dot(subtract(v.slice(0,3),a.H[j].slice(0,3)),C)));
  const positiveDerivativeDenominators=a.H.slice(1).every((_,j)=>a.ext[j+a.p+1]>a.ext[j+1]);
  const endpointUnique=positiveDerivativeDenominators&&curveProgress.every(v=>v>0);
  const offPlaneBySameSign=csign.every(v=>v===1)||csign.every(v=>v===-1);
  const planeRange=offPlaneBySameSign ? planeCoeffs.map(v=>bins(v,N0)) : null;
  rows.push({exactPlane,offPlaneBySameSign,planeRange,endpointUnique,edge:e.index,storedEdge:r.edge,carrier:cv.index,plane:pl.index,planeFace:side[i].face.index,
    swept:swept.index,sweptFace:side[1-i].face.index,section:section?.index??null,
    sectionType:section?.name??null,sweepScaleNonzero:true,vertices:vv.map(v=>[v.v,v.p]),
    exactSavedPlanePoints:vv.map(v=>onPlane({O,N:N0},v.xyz)),
    sectionShape:b?{degree:b.p,periodic:b.periodic,rational:b.rational}:null,
    priorBasisEndpointMatches:r.edgeVertexDistanceSquared.map(w=>w[0]===0),auxNull,priorPlaneIdentity:r.finiteIdentitySupports.find(k=>k.type==="PLANE").exact,priorSpanCount:r.spanCount,
    rawClampedEndpointMatches:rawEndpointMatches, profileTests:profiles});
 }
 return rows;
}
