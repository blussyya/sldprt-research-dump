// Fitted blend surface (fit-run.js JSON) against the exact rolling-ball surface of a blend on two
// B-surface supports: the pipe of radius r round the exact spine (two offsets, solved in
// parameters), between the exact contacts S_i(u_i, v_i).
//   node measure-face-A.js <fit.json> <faceId> [nu] [nv]
// fitted -> exact: radial error | |X - c| - r |, c the nearest exact spine point; the angle of X
// outside the arc between the contacts (times r); the boundary rows v=0,1 against the contacts.
// exact -> fitted: exact surface points (stations x arc angles) to their foot on the fitted surface.
// Points are tagged by their arc-length distance from the spine's T point, since the exact
// intersection near T is a near-tangency (see tend.js).
const g=require('./geo'),X=require('./exact'),S=require('./spines'),L=require('./load')();
const J=JSON.parse(require('fs').readFileSync(process.argv[2]));
const fid=+process.argv[3],NU=+(process.argv[4]||800),NV=+(process.argv[5]||16);
const b=L.face(fid).surface,sp=b.spine,fit=J.faces[fid],F=fit.surface,r=Math.abs(b.range[0]);
const C=S.twoOffsetsOf(sp,'ab');
const poly=S.polyline(C,sp.chart[0],sp.end.p,1e-5);
const tend=JSON.parse(require('fs').readFileSync(__dirname+'/tend-'+fid+'.json'));
const Tp=sp.start.p;
// which offset is which support: contact i = basis of the offset whose basis is b.surfaces[i]
const iA=b.surfaces.indexOf(C.A.b),iB=b.surfaces.indexOf(C.B.b);if(iA<0||iB<0)throw Error('support mapping');
const contact=(st,i)=>i===iA?st.baseA:st.baseB;
const seedState=P=>{let bi=0,bd=Infinity;poly.forEach((q,k)=>{const d=g.dist(q.c,P);if(d<bd){bd=d;bi=k;}});return poly[bi];};
const dT=P=>g.dist(P,Tp);
function measurePoint(Xp){
  const st=seedState(Xp),n=X.nearest(C,Xp,st),c=n.P,w=g.sub(Xp,c),rho=g.norm(w);
  const P0=contact(n.state,0),P1=contact(n.state,1),a0=g.unit(g.sub(P0,c)),a1=g.unit(g.sub(P1,c)),wu=g.unit(w);
  const Th=Math.acos(Math.max(-1,Math.min(1,g.dot(a0,a1)))),t0=Math.acos(Math.max(-1,Math.min(1,g.dot(a0,wu)))),t1=Math.acos(Math.max(-1,Math.min(1,g.dot(a1,wu))));
  const outside=Math.max(0,(t0+t1-Th)/2)*r;   // >0 when X is beyond one of the contacts
  return {radial:Math.abs(rho-r),outside,state:n.state,c,P0,P1,res:n.res,dT:dT(c),along:Math.abs(n.along)};
}
const rows=[];
for(let i=0;i<=NU;i++)for(let j=0;j<=NV;j++){const u=i/NU,v=j/NV,Xp=g.evalS(F,u,v,'poly').p;const m=measurePoint(Xp);
  const row={u,v,radial:m.radial,outside:m.outside,dT:m.dT,res:m.res};
  if(j===0||j===NV){const which=j===0?0:1;row.rowToContact=Math.min(g.dist(Xp,m.P0),g.dist(Xp,m.P1));row.which=g.dist(Xp,m.P0)<g.dist(Xp,m.P1)?0:1;}
  rows.push(row);}
// the face's own extent: vertices' stations
const f=L.face(fid),vs=[...new Set(f.loops.flatMap(l=>l.coedges.flatMap(co=>L.N.edges.get(co.edge).v)))].map(v=>L.N.vertices.get(v).p);
const vdT=vs.map(p=>{const m=measurePoint(p);return m.dT;});
console.log('face',fid,'converter reported',fit.error,'spine',fit.spineError,'| vertices at',vdT.map(x=>x.toExponential(3)).join(', '),'m from T along the spine (straight-line)');
const show=(name,rs,key)=>{const m=rs.reduce((a,x)=>x[key]>a[key]?x:a,rs[0]);const over=rs.filter(x=>x[key]>1e-8).length;
  console.log(' ',name,key,'max',m[key].toExponential(3),'at u',m.u.toFixed(5),'v',m.v.toFixed(3),'dT',m.dT.toExponential(2),'| over 1e-8:',over,'of',rs.length);};
const lo=Math.min(...vdT),hi=Math.max(...vdT);
const inFace=rows.filter(x=>x.dT<=hi+1e-9);
for(const [name,rs] of [['all fitted points',rows],['within the face (dT <= far vertex)',inFace],['face, dT > 1e-5',inFace.filter(x=>x.dT>1e-5)],['face, dT > 1e-4',inFace.filter(x=>x.dT>1e-4)],['dT <= 1e-5',rows.filter(x=>x.dT<=1e-5)]]){
  if(!rs.length)continue;show(name,rs,'radial');show(name,rs,'outside');
  const br=rs.filter(x=>x.rowToContact!==undefined);if(br.length)show(name+' boundary rows',br,'rowToContact');}
// radial error profile along u (max over v)
const prof=[];for(let i=0;i<=NU;i+=NU/40){const rs=rows.filter(x=>Math.abs(x.u-i/NU)<1e-12);prof.push(`u=${(i/NU).toFixed(3)} dT=${rs[0].dT.toExponential(2)} radial=${Math.max(...rs.map(x=>x.radial)).toExponential(2)} row=${Math.max(...rs.filter(x=>x.rowToContact!==undefined).map(x=>x.rowToContact)).toExponential(2)}`);}
console.log(prof.join('\n'));
require('fs').writeFileSync(__dirname+'/measure-face-A-'+fid+'-'+require('path').basename(process.argv[2],'.json')+'.json',JSON.stringify(rows));
