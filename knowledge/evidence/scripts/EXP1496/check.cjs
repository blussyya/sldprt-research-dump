'use strict';

const assert=require('node:assert/strict'), fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const [R,S,ORI,NET,PROOF,CUTS]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),P=require(R+'/src/parasolid/partition');
const X=require(R+'/src/parasolid/xt'),B=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval');
const hash=b=>createHash('sha256').update(b).digest('hex');
const proof=new Map(JSON.parse(fs.readFileSync(PROOF)).rows.filter(r=>r.native?.faces).map(r=>[r.h,r]));
function legacy(raw){
    const a=O.read(raw),sources={};
    for(const e of a.entries)
        if(e.type===2&&/^(?:Default|Config-[0-9]+-Body)$/.test(e.name))sources[e.name]=Buffer.from(a.stream(e));
    const p=P.legacyBody(sources);
    assert(p);
    const v=X.parse(Buffer.from(p.inner),true);
    assert(!v.error&&v.terminated&&v.consumed===v.total);
    return {M:B.build(v),parsed:v};
}
function graph(raw,q){
    if(q.sel.selected===null)return legacy(raw);
    const a=L.archive(raw);
    const safe=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
    const A={...a,names:a.names.filter(n=>safe.test(n)),
        read(n){assert(safe.test(n));return a.read(n);}};
    const r=L.sourceRows(A,{ids:[q.sel.selected]},false).get(q.sel.selected);
    const b=L.graphSections(r,'native');
    assert(b&&b.M.faces.length===q.native.faces);
    return b;
}

const expected=new Map();
for(const l of fs.readFileSync(CUTS,'utf8').trim().split('\n')){
 const r=JSON.parse(l);if(r.status!=='branch sign not shared or near tangent')continue;
 if(!expected.has(r.h))expected.set(r.h,[]);
 expected.get(r.h).push(r);
}
const buf=new DataView(new ArrayBuffer(8));
function nxt(x,d){
 if(!Number.isFinite(x))return x;
 if(x===0)return d*Number.MIN_VALUE;
 buf.setFloat64(0,x);buf.setBigUint64(0,buf.getBigUint64(0)+BigInt(x>0?d:-d));
 return buf.getFloat64(0);
}
const I=x=>[x,x], up=x=>nxt(x,1), dn=x=>nxt(x,-1);
const add=(a,b)=>[dn(a[0]+b[0]),up(a[1]+b[1])],neg=a=>[-a[1],-a[0]],sub=(a,b)=>add(a,neg(b));
const mul=(a,b)=>{const w=[a[0]*b[0],a[0]*b[1],a[1]*b[0],a[1]*b[1]];return [dn(Math.min(...w)),up(Math.max(...w))];};
const sq=a=>[a[0]<=0&&a[1]>=0?0:dn(Math.min(a[0]*a[0],a[1]*a[1])),up(Math.max(a[0]*a[0],a[1]*a[1]))];
const sqrt=a=>[Math.max(0,dn(Math.sqrt(Math.max(0,a[0])))),up(Math.sqrt(a[1]))];
const div=(a,b)=>{assert(b[0]>0);return mul(a,[dn(1/b[1]),up(1/b[0])]);};
const dot=(a,b)=>a.map((v,i)=>mul(v,b[i])).reduce(add);
const cross=(a,b)=>[0,1,2].map(i=>sub(mul(a[(i+1)%3],b[(i+2)%3]),mul(a[(i+2)%3],b[(i+1)%3])));
const vv=(a,b)=>a.map((v,i)=>sub(v,b[i]));
const scale=(a,b)=>a.map(v=>mul(v,b));
const unit=a=>a.map(v=>div(v,sqrt(a.map(sq).reduce(add))));
const sign=a=>a[0]>0?1:a[1]<0?-1:0;
const rawVec=v=>v.map(I);
const det=(a,b,c)=>dot(cross(a,b),c);
const interval=(...aa)=>[Math.min(...aa.map(a=>a[0])),Math.max(...aa.map(a=>a[1]))];
const out=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,f)),h=hash(raw),rows=expected.get(h),q=proof.get(h);
 if(!rows||!q||q.group!==group)continue;
 expected.delete(h);
 const {M,parsed}=graph(raw,q),nodes=new Map(parsed.nodes.map(x=>[x.index,x]));
 for(const r of rows){
  const e=M.edges.get(r.edge);let c=e.curve;while(c.type==='trimmed')c=c.basis;
  const hits=parsed.nodes.filter(x=>x.type===38&&x.values.node_id===c.node).filter(x=>{
    const surface=x.values.surface.map(id=>nodes.get(id));
    return surface.every((z,i)=>z.values.node_id===c.surfaces[i].node);
  });
  if(hits.length!==1){out.push({h,edge:r.edge,status:'raw support join ambiguous'});continue;}
  const support=hits[0].values.surface.map(id=>nodes.get(id).values);
  const i=c.surfaces.findIndex(s=>s.type==='torus'),tv=support[i],p=support[1-i];
  const ax=unit(rawVec(tv.axis)),pn=unit(rawVec(p.normal)),center=rawVec(tv.centre),p0=rawVec(p.pvec);
  const R=I(tv.major_radius),rad=I(tv.minor_radius),B=dot(ax,pn),D=dot(vv(p0,center),pn);
  const np=vv(pn,scale(ax,B)),amp=sqrt(np.map(sq).reduce(add)),ext=unit(np);
  const rawEdges=parsed.nodes.filter(x=>x.type===16&&
      (x.values.node_id===e.id||x.values.node_id===e.displayId||x.values.section_node_id===e.displayId)&&
      nodes.get(x.values.curve)?.values.node_id===e.curve.node);
  const edgePoints=rawEdges.map(x=>{
    const fin=nodes.get(x.values.fin).values, other=nodes.get(fin.other).values;
    return [other.vertex,fin.vertex].map(k=>nodes.get(nodes.get(k).values.point).values.pvec);
  }).filter(pts=>pts.every((p,j)=>p.every((x,k)=>Object.is(x,M.vertices.get(e.v[j]).p[k]))));
  if(edgePoints.length!==1){out.push({h,edge:r.edge,status:'raw EDGE vertex join ambiguous'});continue;}
  const [v0,v1]=edgePoints[0].map(rawVec);
  const radial=v=>{const d=vv(v,center);return unit(vv(d,scale(ax,dot(d,ax))));};
  let u,v;try{u=radial(v0);v=radial(v1);}catch{out.push({h,group,edge:r.edge,code:r.code,status:'singular radial seed'});continue;}
  const disc=a=>sub(mul(sq(rad),add(sq(a),sq(B))),sq(sub(D,mul(R,a))));
  const wideTest=[disc(amp),disc(neg(amp))];
  function orient(w,rr){
   const normal=unit(vv(vv(w,center),scale(rr,R)));
   const normals=i===0?[normal,pn]:[pn,normal];
   const sense=support.map(z=>z.sense==='-'?-1:1);
   const dir=scale(cross(scale(normals[0],I(sense[0])),scale(normals[1],I(sense[1]))),I(e.sameSense?1:-1));
   return dot(dir,cross(ax,rr));
  }
  const o=[orient(v0,u),orient(v1,v)];
  const vertexResidual=[v0,v1].map(w=>{
   const d=vv(w,center),z=dot(d,ax),rho=sqrt(vv(d,scale(ax,z)).map(sq).reduce(add));
   const torus=sub(sqrt(add(sq(sub(rho,R)),sq(z))),rad);
   const vertexRadial=unit(vv(d,scale(ax,z)));
   const phiBranch=sub(mul(dot(vertexRadial,pn),z),mul(B,sub(rho,R)));
   return {plane:dot(vv(w,p0),pn),torus,phiBranch};
  });
  const r0={h,group,edge:r.edge,code:r.code,wideTest,vertexResidual,o};
  const directions=o.map(sign), rootSigns=vertexResidual.map(x=>sign(x.phiBranch));
  const exactA=[dot(u,pn),dot(v,pn)], edgeD=exactA.map(disc);
  const status=(why,extras={})=>out.push({...r0,status:why,rootSigns,directions,edgeD,...extras});
  if(rootSigns.includes(0)){status('uncertain or tangent endpoint branch');continue;}
  if(rootSigns[0]===rootSigns[1]){status('same branch after raw check');continue;}
  if(directions.includes(0)||directions[0]===directions[1]){status('inconsistent return direction');continue;}
  if(edgeD.some(x=>sign(x)!==1)){status('endpoint discriminant not strictly positive');continue;}
  const signs=wideTest.map(sign),quadrants=[u,v].map(w=>sign(det(ext,w,ax)));
  if(signs.includes(0)){status('uncertain angular extremum');continue;}
  if(signs.every(x=>x>0)){status('no adjacent merger');continue;}
  if(signs.every(x=>x<0)&&(quadrants.includes(0)||quadrants[0]!==quadrants[1])){
    status('endpoints in different windows',{quadrants});continue;
  }
  const aa=sub(sq(R),sq(rad));
  if(aa[0]<=0){status('not a ring torus');continue;}
  const centerA=mul(D,R),cc=sub(mul(sq(rad),sq(B)),sq(D));
  const delta=add(sq(centerA),mul(aa,cc));
  if(delta[0]<=0){status('not a simple merger');continue;}
  const root=sqrt(delta),lo=div(sub(centerA,root),aa),hi=div(add(centerA,root),aa);
  const double=signs.every(x=>x<0);
  const targetUpper=double?(-quadrants[0]*directions[0]>0):signs[0]<0;
  const mergerA=targetUpper?hi:lo;
  const turnsSin=double?quadrants[0]:directions[0]*(targetUpper?-1:1);
  if(!(sub(amp,mergerA)[0]>0&&add(amp,mergerA)[0]>0)){status('merger collides with extremum');continue;}
  if(!exactA.every(a=>sub(a,lo)[0]>0&&sub(hi,a)[0]>0)){status('endpoint not enclosed in positive root window');continue;}
  const endpointBound=[v0,v1].map((p,j)=>{
   const A=exactA[j],n=add(sq(A),sq(B)),q=sub(D,mul(R,A));
   const k=scale([sqrt(edgeD[j])],I(rootSigns[j]))[0];
   const radius=add(R,div(sub(mul(A,q),mul(B,k)),n));
   const z=div(add(mul(B,q),mul(A,k)),n);
   const rr=[u,v][j],r=scale(rr,radius),s=scale(ax,z);
   const model=center.map((a,i)=>add(a,add(r[i],s[i])));
   return sqrt(vv(model,p).map(sq).reduce(add))[1];
  });
  const mid=x=>(x[0]+x[1])/2,VV=x=>x.map(mid);
  const X=VV(ext),Z=VV(ax),Y=G.cross(Z,X),N=VV(pn),O=VV(center);
  const angle=w=>{const p=G.sub(w,O);return Math.atan2(G.dot(p,Y),G.dot(p,X));};
  const tau=2*Math.PI,mod=t=>((t%tau)+tau)%tau;
  const tm=turnsSin*Math.acos(mid(mergerA)/mid(amp));
  const path=[mod(directions[0]*(tm-angle(VV(v0)))),mod(directions[1]*(angle(VV(v1))-tm))];
  let inside=0,outside=0,unknown=0,maxSupport=0,maxInsideSupport=0,maxOutsideSupport=0;
  for(const p of c.chart.slice(1,-1)){
   const w=rawVec(p),d=vv(w,center),z=dot(d,ax),rho=sqrt(vv(d,scale(ax,z)).map(sq).reduce(add));
   const rr=radial(w),a=dot(rr,pn),v=sign(sub(mul(a,z),mul(B,sub(rho,R))));
   const torus=sub(sqrt(add(sq(sub(rho,R)),sq(z))),rad),plane=dot(vv(w,p0),pn);
   const res=Math.max(...torus.map(Math.abs),...plane.map(Math.abs));maxSupport=Math.max(maxSupport,res);
   const k=rootSigns.indexOf(v),quad=sign(det(ext,rr,ax));
   if(k<0||!double||quad===0){unknown++;continue;}
   const low=targetUpper?exactA[k]:mergerA,high=targetUpper?mergerA:exactA[k];
   if(quad!==quadrants[0]||sign(sub(a,low))===-1||sign(sub(high,a))===-1){
     outside++;maxOutsideSupport=Math.max(maxOutsideSupport,res);
   }else if(sign(sub(a,low))===1&&sign(sub(high,a))===1){
     inside++;maxInsideSupport=Math.max(maxInsideSupport,res);
   }else unknown++;
  }
  const alternateMergerA=double?(targetUpper?lo:hi):mergerA;
  const alternateTurnSin=double?turnsSin:-turnsSin;
  const reversedDifferent=alternateTurnSin!==turnsSin||sign(sub(alternateMergerA,mergerA))!==0;
  status('certified first merger and return',{quadrants,endpointBoundMetres:endpointBound,window:double?'two windows':'one window',mergerA,turnsSin,path,alternateMergerA,alternateTurnSin,reversedDifferent,
    chart:{inside,outside,unknown,maxSupport,maxInsideSupport,maxOutsideSupport}});
 }
}
assert.equal(expected.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.edge-b.edge)));
