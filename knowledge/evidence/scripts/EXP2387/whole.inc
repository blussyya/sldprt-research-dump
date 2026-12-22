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
  const sweFace=side[1-i].face;
  const local=[],geom=[];
  for(let j=ptr(sweFace,'loop');j;){
   const l=N.get(j),arr=[],set=new Set();assert(l.type===15&&ptr(l,'face')===sweFace.index);
   let z=get(l,'fin');
   while(!set.has(z.index)){
    const tt=z,ed=get(tt,'edge'),oc=get(tt,'other'),c=get(ed,'curve'),fw=get(tt,'forward');
    assert(tt.type===17&&ptr(tt,'loop')===l.index&&ptr(oc,'other')===tt.index&&ptr(oc,'edge')===ed.index&&
           ptr(ed,'owner')===body.ptr&&ptr(fw,'backward')===tt.index&&ptr(get(fw,'other'),'vertex')===ptr(tt,'vertex'));
    assert(senseWord(tt)===-senseWord(oc));
    set.add(z.index);
    const [v,w]=[oc,tt].map(vertex),sec=c.name==='B_CURVE'?profile(c):null;
    const ll=sec?layout(sec,b,D,false):null;
    let clamped=null,lineExact=null,lineAlongSweep=null,aux=[ptr(tt,'curve'),ptr(oc,'curve')];
    if(sec&&sec.ext.slice(0,sec.p+1).every(t=>t===sec.ext[0])&&sec.ext.slice(-sec.p-1).every(t=>t===sec.ext.at(-1))){
      const cc=[sec.H[0],sec.H.at(-1)];
      if(senseWord(tt)*senseWord(c)===-1)cc.reverse();
      clamped=cc.map((t,i)=>t.slice(0,3).every((u,k)=>u*U===[v,w][i].xyz[k]*t[3]));
    }
    if(c.name==='LINE'){
      const origin=words(c,'pvec'),d=words(c,'direction');
      assert(!zero(d));
      lineExact=[v,w].map(p=>zero(cross(subtract(p.xyz,origin),d)));
      lineAlongSweep=zero(cross(d,D));
    }
    const other=trace(oc);
    let ownPlane=null;
    if(other.support.name==='PLANE'){
       const O=words(other.support,'pvec'),N0=words(other.support,'normal');assert(!zero(N0));
       ownPlane=[v,w].map(f=>onPlane({O,N:N0},f.xyz));
       if(sec)ownPlane.push(sec.H.every(h=>dot(N0,h.slice(0,3).map((u,i)=>u*U-O[i]*h[3]))===0n));
    }
    geom.push({v,w,curve:c,sec,fin:tt,peer:oc,other,clamped,aux,lineExact,lineAlongSweep});
    arr.push({fin:tt.index,edge:ed.index,carrier:c.index,type:c.name,peerFace:other.face.index,peerType:other.support.name,
              ends:[v.v,w.v],points:[v.p,w.p],rawLayout:ll,clampedMatches:clamped,finAuxiliary:aux,lineExact,lineAlongSweep,peerPlane:ownPlane});
    z=fw;
   }
   assert(z.index===ptr(l,'fin'));local.push({loop:j,uses:arr});j=ptr(l,'next');
  }
  function finiteBand(){
    assert(!b.periodic&&!b.rational&&b.p===3&&local.length===1&&geom.length===4&&ptr(swept,'owner')===sweFace.index);
    const clamped=v=>v.ext.slice(0,v.p+1).every(x=>x===v.ext[0])&&v.ext.slice(-v.p-1).every(x=>x===v.ext.at(-1));
    assert(clamped(b));
    const arcs=geom.filter(x=>x.curve.name==='B_CURVE'),guides=geom.filter(x=>x.curve.name==='LINE');
    assert(arcs.length===2&&guides.length===2&&geom.every(q=>q.aux.every(v=>v===0)));
    const [base]=arcs.filter(x=>x.curve.index===section.index),[translated]=arcs.filter(x=>x.curve.index!==section.index);
    assert(base&&translated&&arcs.every(x=>x.clamped.every(Boolean)&&layout(x.sec,b,D,false).constantAxialTranslation));
    const pts=b.H.map(p=>p.slice(0,3)),T=subtract(translated.sec.H[0].slice(0,3),pts[0]);
    assert(!zero(T)&&zero(cross(T,D)));
    const chord=subtract(pts.at(-1),pts[0]),D2=sq(D);
    const lp=chord.map((u,i)=>u*D2-D[i]*dot(chord,D));
    assert(!zero(lp)&&dot(lp,D)===0n);
    const ss=pts.slice(1).map((v,i)=>sign(dot(subtract(v,pts[i]),lp)));
    const derivativeDenominators=pts.slice(1).map((v,i)=>b.ext[i+b.p+1]-b.ext[i+1]);
    const freshK=Array.from(new Set(b.ext));
    const c1=freshK.slice(1,-1).every(k=>b.ext.filter(x=>x===k).length<=2);
    assert(sq(D)===U*U&&derivativeDenominators.every(v=>v>0n)&&c1);
    const direction=sign(dot(T,D)),add=(p,q)=>p.map((x,i)=>x+q[i]);
    const eq=(x,y)=>zero(subtract(x,y));
    const corners=[pts[0],pts.at(-1),add(pts[0],T),add(pts.at(-1),T)];
    const expected=[[0,0],[1,0],[0,1],[1,1]];
    const coord=q=>corners.findIndex(p=>eq(p,q.xyz));
    const boundary=geom.map(x=>[coord(x.v),coord(x.w)]);
    assert(boundary.flat().every(x=>x>=0)&&new Set(boundary.map(q=>q[0])).size===4);
    assert(arcs.every(x=>{
       const a0=expected[coord(x.v)],b0=expected[coord(x.w)];
       return a0[1]===b0[1]&&a0[0]!==b0[0];
    }));
    const guideProof=[];
    for(const x of guides){
       const a0=expected[coord(x.v)],b0=expected[coord(x.w)];
       assert(a0[0]===b0[0]&&a0[1]!==b0[1]&&x.lineExact.every(Boolean)&&x.lineAlongSweep);
       const pp=x.other.support;
       assert(pp.name==='SWEPT_SURF');
       const pd=words(pp,'sweep'),[ps]=words(pp,'scale'),cb=get(pp,'section'),pb=profile(cb);
       let match=null;
       if(!zero(pd)&&ps!==0n&&zero(cross(pd,D))&&pb&&!pb.periodic&&!pb.rational&&clamped(pb)){
          const v=[pb.H[0],pb.H.at(-1)].map(h=>h.slice(0,3));
          match=v.map(O=>[x.v,x.w].every(V=>zero(cross(subtract(V.xyz,O),pd))));
       }
       guideProof.push({edge:ptr(x.fin,'edge'),peerFace:x.other.face.index,peerSweep:pp.index,peerSection:cb.index,
                        bothActualLineEndpointsOnOneLiteralPeerEndGenerator:match?.filter(x=>x).length===1,
                        matchedPeerProfileEndpoint:match});
    }
    const wind=boundary.reduce((v,[a,b])=>v+expected[a][0]*expected[b][1]-expected[b][0]*expected[a][1],0);
    assert(Math.abs(wind)===2&&sign(wind)===direction*senseWord(section)*senseWord(sweFace)*senseWord(swept));
    return {temporaryAxialDotInteger:String(dot(T,D)),literalSectionCurve:section.index,translatedCurve:translated.curve.index,
            strictProjectedControlDiffSigns:ss,projectedDerivativeStrictPositive:ss.every(z=>z===1),
            exactCornerClosure:boundary,loopWindingInSectionAndPositiveTranslationChart:sign(wind),reversedFaceSenseRejected:sign(wind)!==-direction*senseWord(section)*senseWord(sweFace)*senseWord(swept),
            translationAlongSweepDirectionSign:direction,literalSweepScaleSign:sign(scale),sectionSense:senseWord(section),literalSweepAxisExactlyUnit:true,
            finiteTranslationDistanceMetres:bins(dot(T,D),D),projectedDerivativePositiveDenominators:true,sectionAtLeastC1AtInteriorKnots:c1,
            faceSense:senseWord(sweFace),sweptSense:senseWord(swept),guideProof};
  }
  rows.push({edge:e.index,storedEdge:r.edge,carrier:cv.index,plane:pl.index,planeFace:side[i].face.index,
    swept:swept.index,sweptFace:side[1-i].face.index,section:section?.index??null,
    sectionType:section?.name??null,sweepScaleNonzero:true,vertices:vv.map(v=>[v.v,v.p]),
    exactSavedPlanePoints:vv.map(v=>onPlane({O,N:N0},v.xyz)),
    sectionShape:b?{degree:b.p,periodic:b.periodic,rational:b.rational}:null,
    priorBasisEndpointMatches:r.edgeVertexDistanceSquared.map(w=>w[0]===0),
    rawClampedEndpointMatches:rawEndpointMatches, profileTests:profiles,
    finAuxiliaryCurve:[ptr(o,'curve'),ptr(f,'curve')],
    adjoiningFaceLoops:local,
    finitePatch:finiteBand(),
    nativeExactInput:{
      knots:a.ext.map(String),control:a.H.map(x=>x.map(String)),sweepDirection:D.map(String),
      plane:[O.map(String),N0.map(String)],vertices:vv.map(v=>v.xyz.map(String)),
      sense:r.rawParameterSign,priorCoplanar:r.finiteIdentitySupports.find(x=>x.type==='PLANE').positiveSpans,
      priorSpanCount:r.spanCount
    }});
 }
 return rows;
}
