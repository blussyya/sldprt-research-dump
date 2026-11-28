// EXP-123 (NQ-077): where a blend face's fit misses. Fit it, then scan the fitted surface along u
// (4,001 stations x 11 v) for |X - spine(t)| - r, the fit's own measure. At the worst stations:
// the spine parameter, the two contacts and the section angle, and the contacts' distance from
// their supports. CONV picks the converter. usage: node locate.js <part> <face id>
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),F=require(R+'/src/brep/fit'),G=require(R+'/src/geom/eval'),fs=require('fs');
const M=N.build(S.readBrep(fs.readFileSync(process.argv[2])).parsed),f=M.faces.find(x=>x.id===+process.argv[3]),b=f.surface;
const res=F.blendSurface(b,f,M,{tolerance:1e-8}),surf=res.surface,[t0,t1]=res.uRange,sp=F.spineOf(b,1e-8).curve,r=Math.abs(b.range[0]),x=v=>v.toExponential(2);
const rows=[];
for(let i=0;i<=4000;i++){const u=i/4000;let e=0,ev=0;for(let k=0;k<=10;k++){const v=k/10,X=G.bsplineSurface(surf,u,v).p,t=G.curveProject(sp,X).t,d=Math.abs(G.dist(X,G.curvePoint(sp,t))-r);if(d>e){e=d;ev=v;}}rows.push({u,e,v:ev});}
const bad=rows.filter(q=>q.e>1e-8);console.log(`fit error ${x(res.error)}; stations over 1e-8: ${bad.length} of 4001; spine range ${t0}..${t1}`);
// group consecutive bad stations
const groups=[];for(const q of bad){const g=groups[groups.length-1];if(g&&Math.abs(q.u-g.end)<1.5/4000){g.end=q.u;if(q.e>g.max.e)g.max=q;}else groups.push({start:q.u,end:q.u,max:q});}
for(const g of groups){const t=t0+(t1-t0)*g.max.u,c=G.curvePoint(sp,t),P=[0,1].map(i=>F.contact(b,i,c,new Map()));
  const a1=G.sub(P[0],c),a2=G.sub(P[1],c),th=Math.acos(Math.max(-1,Math.min(1,G.dot(a1,a2)/(G.norm(a1)*G.norm(a2)))));
  const onSup=P.map((p,i)=>{const s=b.surfaces[i];try{const q=G.surfaceInverse(s,p);return x(G.dist(G.surfaceEval(s,q.u,q.v).p,p));}catch(err){return err.message.slice(0,40);}});
  console.log(`u ${g.start.toFixed(5)}..${g.end.toFixed(5)} (spine t ${(t0+(t1-t0)*g.start).toFixed(6)}..${(t0+(t1-t0)*g.end).toFixed(6)}): worst ${x(g.max.e)} at v ${g.max.v}; section angle ${(th*180/Math.PI).toFixed(4)} deg; contacts ${x(G.norm(a1)-r)}, ${x(G.norm(a2)-r)} from radius, on their supports ${onSup.join(', ')}`);}
