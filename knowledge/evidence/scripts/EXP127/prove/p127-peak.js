// Second method for one stretch of a row: the exact contact curve as a dense polyline of exact
// points (stations every <= 5 nm, marched here), the row as a dense polyline (du = 2e-7), and
// point-to-polyline distances both ways. Usage: node p127-peak.js <face> <fit.json> <row v> <u0> <u1>
const E=require('./exact'),L=require('./lib'),fs=require('fs');
const [,,FACE,FIT,VB,U0,U1]=process.argv,vb=+VB,u0=+U0,u1=+U1;
const X=E.setup(+FACE),f=JSON.parse(fs.readFileSync(FIT)),s={du:f.surface.du,dv:f.surface.dv,ku:f.surface.ku,kv:f.surface.kv,ctrl:f.surface.ctrl,weights:f.surface.weights};
const row=u=>L.surf(s,u,vb).p;
// row polyline
const R=[];for(let u=u0;u<=u1+1e-12;u+=2e-7)R.push({u,p:row(u)});
// exact contact polyline: march from the station whose contact is nearest row(u0)-ish, both ways,
// until past the ends of this stretch
const a=row(u0),b=row(u1),mid=row((u0+u1)/2);
const ch=X.spine.chart;let k=0;ch.forEach((c,i)=>{if(L.dist(c,mid)<L.dist(ch[k],mid))k=i;});
// start: station in the plane through the chart point nearest the stretch, then march
const dir0=L.sub(b,a);
const runTo=(end,dir)=>E.march(X,ch[k],dir,5e-9,(st,out)=>{const t=out.length>1?L.unit(L.sub(st.C,out[out.length-2].C)):L.unit(dir);return L.dot(L.sub(st.P[vb],end),L.unit(dir0))*Math.sign(L.dot(dir,dir0))>2e-6;},{maxTurn:0.01,h0:5e-9});
// march from the chart point to the stretch start with larger steps first, then fine
const coarse=E.march(X,ch[k],L.dot(L.sub(mid,ch[k]),dir0)>0?dir0:L.mul(dir0,-1),2e-6,(st)=>Math.abs(L.dot(L.sub(st.P[vb],mid),L.unit(dir0)))<5e-6,{maxTurn:0.01});
const st0=coarse[coarse.length-1];
const fwd=E.march(X,st0.C,dir0,5e-9,(st)=>L.dot(L.sub(st.P[vb],b),L.unit(dir0))>2e-6,{maxTurn:0.01,h0:5e-9});
const bwd=E.march(X,st0.C,L.mul(dir0,-1),5e-9,(st)=>L.dot(L.sub(st.P[vb],a),L.unit(dir0))<-2e-6,{maxTurn:0.01,h0:5e-9});
const P=[...bwd.slice(1).reverse(),...fwd];
console.log(`exact polyline: ${P.length} stations, max spacing ${Math.max(...P.slice(1).map((q,i)=>L.dist(q.P[vb],P[i].P[vb]))).toExponential(2)} m, max residual ${Math.max(...P.map(q=>q.res)).toExponential(1)}`);
const seg=(q,pts)=>{let best=Infinity,bi=0;for(let i=0;i+1<pts.length;i++){const A=pts[i],B=pts[i+1],ab=L.sub(B,A),t=Math.max(0,Math.min(1,L.dot(L.sub(q,A),ab)/L.dot(ab,ab))),d=L.dist(q,L.add(A,L.mul(ab,t)));if(d<best){best=d;bi=i;}}return {d:best,i:bi};};
const Pp=P.map(q=>q.P[vb]),Rp=R.map(q=>q.p);
let m1={d:0},m2={d:0};
for(let i=0;i<R.length;i+=5){const o=seg(R[i].p,Pp);if(o.i===0||o.i===Pp.length-2)continue;if(o.d>m1.d)m1={d:o.d,u:R[i].u,st:P[o.i]};}
for(let i=0;i<P.length;i+=5){const o=seg(Pp[i],Rp);if(o.i===0||o.i===Rp.length-2)continue;if(o.d>m2.d)m2={d:o.d,u:R[o.i].u,st:P[i]};}
console.log(`row v=${vb}, u ${u0}..${u1}: row to exact contact curve max ${m1.d.toExponential(4)} m at u=${m1.u.toFixed(6)}; exact contact curve to row max ${m2.d.toExponential(4)} m at u=${m2.u.toFixed(6)}`);
console.log(`  station at the row-to-curve maximum: unknowns (${m1.st.x.map(x=>x.toFixed(8)).join(', ')}) [${X.kind==='two'?'u0,v0 on support 0; u1,v1 on support 1':'B; A; D'}]`);
// the support's knot range and where the contact curve leaves it
const S=X.S[vb],[[ua,ub],[va,vb2]]=L.prange(S);console.log(`  support ${vb} (node ${S.node}) range u ${ua}..${ub} v ${va}..${vb2}`);
let cross=null;for(let i=1;i<P.length;i++){const p0=P[i-1].x.slice(2*vb,2*vb+2),p1=P[i].x.slice(2*vb,2*vb+2);
  const out0=p0[0]<ua||p0[0]>ub||p0[1]<va||p0[1]>vb2,out1=p1[0]<ua||p1[0]>ub||p1[1]<va||p1[1]>vb2;if(out0!==out1){cross={p:P[i].P[vb],x:p1};break;}}
if(cross){const o=seg(cross.p,Rp);console.log(`  the exact contact curve crosses the support's knot range boundary at u=${R[o.i].u.toFixed(6)} of the row (support params ${cross.x.map(x=>x.toFixed(8)).join(', ')})`);}
else console.log('  no knot-range boundary crossing in this stretch');
// local profile: row-to-curve every 1e-4 in u
const prof=[];for(let i=0;i<R.length;i+=Math.round(1e-4/2e-7)){const o=seg(R[i].p,Pp);if(o.i===0||o.i===Pp.length-2)continue;prof.push(R[i].u.toFixed(4)+':'+o.d.toExponential(2));}
console.log('  profile (u: distance):',prof.join(' '));
