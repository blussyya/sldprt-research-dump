const priorFile=process.env.EXP1736;
const old=JSON.parse(fs.readFileSync(priorFile));
const q=old.rows.find(x=>x.h.startsWith('7920fd2d'));
assert(q?.c===5000&&q.cfg===0);
const ids=new Map([[771,907],[661,652]]);
const selection=JSON.parse(fs.readFileSync(CHECK)).rows.find(x=>x.h===q.h&&x.group==='net');
assert(selection.sel.selected===q.cfg);
const candidates=[];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f))continue;
 const file=fs.readFileSync(path.join(ROOT,f));
 if(sha(file)!==q.h)continue;
 candidates.push(file);break;
}
assert.equal(candidates.length,1);
const file=candidates[0],a=L.archive(file);
assert.equal(a.code,q.c);
const matches=a.names.filter(n=>/^(?:Contents\/)?(?:Config-0-)?Partition$/i.test(n));
assert.equal(matches.length,1);
const s=a.read(matches[0]),ps=P.sections(s,0,codec);
assert(!ps.error&&ps.out[0].kind==='partition');
const raw=Buffer.from(ps.out[0].body),g=X.parse(raw,true);
assert(!g.error&&g.terminated&&g.consumed===g.total&&!g.header.littleEndian);
assert(sha(s)===q.streamDigest&&sha(raw)===q.expandedDigest);
const by=new Map(g.nodes.map(n=>[n.index,n]));
const spans=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
function tripleBits(node,field){
 const b=spans.get(node.index+':'+node.name+'.'+field);
 assert(b&&b.end-b.start===24&&node.values[field].every((f,i)=>Object.is(f,raw.readDoubleBE(b.start+8*i))));
 return raw.subarray(b.start,b.end);
}
const back=(node,field)=>by.get(node?.values[field]);
const bodyRows=L.bodies(g);
const found=[];
for(const [sid,fid] of ids){
 const oldRow=q.records.find(x=>x.surface===sid);
 assert(oldRow?.faceOwner===fid&&!oldRow.wrap[1].boundary.sample.some(Boolean));
 const surf=by.get(sid),face=by.get(fid),n=back(surf,'nurbs'),data=back(surf,'data');
 assert(surf.name==='B_SURFACE'&&face.name==='FACE'&&n.name==='NURBS_SURF'&&data.name==='SURFACE_DATA');
 assert.equal(back(face,'surface'),surf);assert.equal(back(surf,'owner'),face);
 const intervalKeys=['uint','vint'];
 assert(intervalKeys.every(k=>data.values['original_'+k].every((x,i)=>Object.is(x,data.values['extended_'+k][i]))));
 const bodies=[];
 for(const field of ['shell','front_shell']){
   const sh=back(face,field);
   if(!sh)continue;
   const reg=back(sh,'region'),bb=back(sh,'body')??back(reg,'body'),src=bodyRows.find(x=>x.ptr===bb?.index);
   assert(sh.name==='SHELL'&&reg?.name==='REGION'&&bb?.name==='BODY'&&src);
   assert(back(reg,'body')===bb&&back(reg,'shell')===sh);
   bodies.push({field,body:bb.index,shell:sh.index,region:reg.index,regionType:reg.values.type,member:src.member,bodyType:src.type});
 }
 assert(bodies.length&&bodies.some(b=>b.member!==0));
 const v=n.values;
 const flat=back(n,'bspline_vertices').values.vertices;
 const knotsU=back(n,'u_knots').values.knots.flatMap((x,i)=>Array(back(n,'u_knot_mult').values.mult[i]).fill(dyadic(x)));
 const V=back(n,'v_knots').values.knots.flatMap((x,i)=>Array(back(n,'v_knot_mult').values.mult[i]).fill(dyadic(x)));
 const d=v.vertex_dim,nu=v.n_u_vertices,nv=v.n_v_vertices;
 assert(v.u_degree===1&&nu===2&&!v.u_periodic&&v.v_periodic);
 const boundaries=[[],[]];
 for(let i=0;i<nu;i++){
   const c=Array.from({length:nv},(_,j)=>{const x=flat.slice(d*(i*nv+j),d*(i*nv+j+1)).map(dyadic);if(!v.rational)x.push(F(1n));return x;});
   boundaries[0].push(evalSpline(c,V,v.v_degree,V[v.v_degree]));
   boundaries[1].push(evalSpline(c,V,v.v_degree,V[nv]));
 }
 const metricExponent=q=>{
   assert(q[0]>0n);
   let n=0,lo=F(1n);
   if(cmp(q,lo)>=0n){while(cmp(q,mul(lo,F(4n)))>=0n){n++;lo=mul(lo,F(4n));}}
   else{while(cmp(q,lo)<0n){n--;lo=div(lo,F(4n));}}
   assert(cmp(q,lo)>=0n&&cmp(q,mul(lo,F(4n)))<0n);
   return n;
 };
 const distanceBin=(a,b)=>{
   const q=a.reduce((sum,t,i)=>{const d=sub(t,b[i]);return add(sum,mul(d,d));},F(0n));
   return q[0]?metricExponent(q):null;
 };
 function nativePath(carrier){
   const trim=carrier?.name==='TRIMMED_CURVE'?carrier:null;
   const base=back(trim,'basis_curve')??carrier;
   if(!trim||base?.name!=='SP_CURVE')return null;
   const curve=back(base,'b_curve'), cc=back(curve,'nurbs');
   if(curve?.name!=='B_CURVE'||cc?.name!=='NURBS_CURVE')return null;
   const ks=back(cc,'knots'), km=back(cc,'knot_mult'), ctrl=back(cc,'bspline_vertices');
   assert(ks?.name==='KNOT_SET'&&km?.name==='KNOT_MULT'&&ctrl?.name==='BSPLINE_VERTICES');
   const v=cc.values,k=ks.values.knots.flatMap((x,i)=>Array(km.values.mult[i]).fill(dyadic(x)));
   assert(k.length===v.n_vertices+v.degree+1&&v.vertex_dim===(v.rational?3:2));
   assert(ctrl.values.vertices.length===v.n_vertices*v.vertex_dim);
   const C=Array.from({length:v.n_vertices},(_,i)=>{const row=ctrl.values.vertices.slice(i*v.vertex_dim,(i+1)*v.vertex_dim).map(dyadic);
        if(!v.rational)row.push(F(1n));assert(row[2][0]>0n); return row;});
   const [t0,t1]=[trim.values.parm_1,trim.values.parm_2].map(dyadic);
   const inside=[t0,t1].every(t=>cmp(t,k[v.degree])>=0n&&cmp(t,k[v.n_vertices])<=0n);
   const report={trimNode:trim.index,spNode:base.index,surface:base.values.surface,original:base.values.original,
     originalType:back(base,'original')?.name??null,fullCurveDomain:cmp(t0,k[v.degree])===0n&&cmp(t1,k[v.n_vertices])===0n,
     degree:v.degree,count:v.n_vertices,rational:v.rational,insideCurveDomain:inside,order:Math.sign(Number(cmp(t1,t0)))};
   if(!inside||base.values.surface!==sid)return report;
   const evaluate=t=>{const z=evalSpline(C,k,v.degree,t);return [div(z[0],z[2]),div(z[1],z[2])];};
   const ep=[evaluate(t0),evaluate(t1)];
   const U=data.values.original_uint.map(dyadic),V=data.values.original_vint.map(dyadic);
   const allConstantU=U.map(u=>C.every(c=>cmp(c[0],mul(u,c[2]))===0n));
   const endpoints=ep.map(p=>({u:U.map(u=>cmp(u,p[0])===0n),v:V.map(v=>cmp(v,p[1])===0n)}));
   const vCtrl=C.map(c=>div(c[1],c[2]));
   const dv=vCtrl.slice(1).map((v,i)=>cmp(v,vCtrl[i]));
   const monotoneControlSigns=[dv.every(v=>v>=0n),dv.every(v=>v<=0n)];
   const uConstant=cmp(ep[0][0],ep[1][0])===0n&&C.every(c=>cmp(c[0],mul(ep[0][0],c[2]))===0n);
   const allInsideU=C.every(c=>cmp(c[0],mul(U[0],c[2]))>=0n&&cmp(c[0],mul(U[1],c[2]))<=0n);
   const same=(a,b)=>a.length===b.length&&a.every((x,i)=>cmp(x,b[i])===0n);
   const uDomainSigns=ep.map(p=>U.map(t=>Math.sign(Number(cmp(p[0],t)))));
   const outsideU=uDomainSigns.some(z=>z[0]<0||z[1]>0);
   const evaluated=outsideU?null:ep.map((p,i)=>{
     const at=endpoints[i].v.indexOf(true);
     assert(at>=0&&cmp(p[0],U[0])>=0n&&cmp(p[0],U[1])<=0n);
     const h=evalSpline(boundaries[at],knotsU,1,p[0]);
     return h.slice(0,3).map(x=>div(x,h[3]));
   });
   const wrapper=[trim.values.point_1,trim.values.point_2];
   const available=wrapper.every(x=>x?.length===3&&x.every(Number.isFinite));
   return {...report,constantU:uConstant,allControlUInsideSurface:allInsideU,
           constantBoundaryU:allConstantU,uvEndpointMatches:endpoints,monotoneControlSigns,
           uDomainSigns,
           belowUParameterBinLowerPow2:outsideU&&uDomainSigns.every(z=>z[0]<0)?ep.map(p=>distanceBin([p[0]],[U[0]])):null,
           exact3dEndpointGapMetresBinLowerPow2:evaluated?distanceBin(...evaluated):null,
           equalExact3dEndpoints:evaluated?same(...evaluated):null,
           wrapperPointsAvailable:available,
           wrapperPointsEqual:available?same(...wrapper.map(a=>a.map(dyadic))):null,
           rawWrapperPointBytesEqual:available?tripleBits(trim,'point_1').equals(tripleBits(trim,'point_2')):null,
           literalEndpointMatchesWrapper:available&&evaluated?wrapper.map((a,i)=>same(a.map(dyadic),evaluated[i])):null,
           wrapperEndpointGapMetresBinLowerPow2:available&&evaluated?wrapper.map((a,i)=>distanceBin(a.map(dyadic),evaluated[i])):null};

 }
 const loops=[];
 const lseen=new Set();
 for(let loop=back(face,'loop');loop;loop=back(loop,'next')){
   assert(loop.name==='LOOP'&&back(loop,'face')===face&&!lseen.has(loop.index));
   lseen.add(loop.index);
   const start=back(loop,'fin'),finrows=[],visited=new Set();
   assert(start?.name==='FIN');
   for(let f=start;!visited.has(f.index);f=back(f,'forward')){
      assert(f.name==='FIN'&&back(f,'loop')===loop);
      visited.add(f.index);
      const next=back(f,'forward'),opp=back(f,'other'),e=back(f,'edge'),oF=back(back(opp,'loop'),'face');
      assert(next?.name==='FIN'&&back(next,'backward')===f);
      assert(e?.name==='EDGE'&&opp?.name==='FIN'&&back(opp,'other')===f&&back(opp,'edge')===e);
      assert(bodies.some(b=>b.body===e.values.owner));
      function cinfo(v){
        if(!v)return null;
        const b=back(v,'basis_curve'),s=back(v,'surface');
        return {id:v.index,type:v.name,basis:b?.name??null,surface:s?.index??null,sameFaceSupport:s===surf};
      }
      finrows.push({fid:f.index,other:opp.index,eid:e.index,edgeOwner:e.values.owner,opposedLoop:opp.values.loop,otherFace:oF?.index??null,otherSupport:back(oF,'surface')?.name??null,
        v0:f.values.vertex,v1:opp.values.vertex,finCurve:cinfo(back(f,'curve')),otherFINCurve:cinfo(back(opp,'curve')),
        carrier:cinfo(back(e,'curve')),sense:f.values.sense,otherSense:opp.values.sense,
        nativeUV:nativePath(back(f,'curve')),opposedNativeUV:nativePath(back(opp,'curve'))});
   }
   assert.equal(back(by.get(finrows.at(-1).fid),'forward'),start);
   loops.push({loop:loop.index,rows:finrows});
 }
 const directRefs=g.nodes.filter(x=>x.name==='SP_CURVE'&&x.pointers.some(p=>p.target===sid));
 const sameNurbs=g.nodes.filter(x=>x!==surf&&x.name==='B_SURFACE'&&back(x,'nurbs')===n);
 const seamRows=loops.flatMap(x=>x.rows).filter(x=>x.otherFace===fid);
 const displacement=(x,y)=>x.slice(0,3).map((v,i)=>sub(div(v,x[3]),div(y[i],y[3])));
 const zero=x=>x.every(t=>t[0]===0n);
 const crossV=(a,b)=>[0,1,2].map(i=>sub(mul(a[(i+1)%3],b[(i+2)%3]),mul(a[(i+2)%3],b[(i+1)%3])));
 const D=boundaries.map(x=>displacement(x[1],x[0]));
 assert(D.every(x=>!zero(x)));
 const sameRuling=zero(crossV(D[0],D[1]))&&zero(crossV(D[0],displacement(boundaries[1][0],boundaries[0][0])));
 const alternateForms=Object.fromEntries(['analytic_form','swept_form','spun_form','blend_form'].map(k=>[k,data.values[k]]));
 assert(Object.values(alternateForms).every(x=>x===0));
 const rawKnotHeads={u:knotsU.length,v:V.length};
 found.push({sid,fid,bodyRoutes:bodies,loops,faceSense:face.values.sense,surfaceSense:surf.values.sense,
             sameFaceFINs:seamRows.length,curvesReferencingSurface:directRefs.map(x=>x.index),sameNurbs:sameNurbs.map(x=>x.index),alternateForms,
             alternateEndpointPair:[0,1].map(i=>zero(displacement(boundaries[0][i],boundaries[1][1-i]))),
             sameAffineBoundaryLineUnderReparameterization:sameRuling,nondegenerateBoundaryDirections:true,
             knots:rawKnotHeads,nurbs:{id:n.index,degree:[v.u_degree,v.v_degree],count:[nu,nv],
                   closed:[v.u_closed??null,v.v_closed??null],periodic:[v.u_periodic,v.v_periodic],rational:v.rational}});
}
console.log(JSON.stringify({h:q.h,c:q.c,cfg:q.cfg,streamDigest:q.streamDigest,expandedDigest:q.expandedDigest,records:found}));
