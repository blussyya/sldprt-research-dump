// Claims 3 and 5 from the trims. Every fin curve on a blend here is a TRIMMED_CURVE of an SP_CURVE with
// parm_1/parm_2 at point_1/point_2, so the file gives Parasolid's own (u, v) at both ends of each fin.
// (1) no fitting: at ends with v = 0 or 1, which support is the point on (distance to the exact support)?
// (2) with the blend's spine (fitted by converter 31a5f28): u against the spine arc length s, and v
//     against the angle fraction phi across the section (phi = 0 at support 0's contact).
// usage: node c5c_trim.js [file] [blend,blend,..|all] [seconds budget for spine fits]
const fs=require('fs');const {FACE}=require('./lib');const R=require('path').resolve(__dirname,'conv-31a5f28');
const S=require(R+'/src'),Nat=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),Fit=require(R+'/src/brep/fit');
const file=process.argv[2]||FACE,want=process.argv[3]||'all',budget=(+process.argv[4]||300)*1000;
const parsed=S.readBrep(fs.readFileSync(file)).parsed,M=Nat.build(parsed);const node=new Map(parsed.nodes.map(n=>[n.index,n]));
// blend surfaces by node id (through the faces, so they are the reader's objects)
const bl=new Map();const walk=s=>{if(!s||bl.has(s.node)&&s.type==='blend')return;if(s.type==='blend'){bl.set(s.node,s);s.surfaces.forEach(walk);}else if(s.type==='offset')walk(s.basis);};
for(const f of M.faces)walk(f.surface);
for(const e of M.edges.values())for(const pc of e.pcurves||[]){let k=pc.curve;if(k.type==='trimmed')k=k.basis;if(k.type==='spcurve')walk(k.surface);}
function dsup(Sf,x,d=0){if(Sf.type==='blend'){if(Math.abs(Sf.range[0])<1e-12&&Math.abs(Sf.range[1])<1e-12&&d<3)return Math.max(...Sf.surfaces.map(q=>dsup(q,x,d+1)));return NaN;}
  if(Sf.type==='blendBound')return NaN;
  if(Sf.type==='bspline'){const r=G.surfaceInverse(Sf,x),e=G.surfaceEval(Sf,r.u,r.v);return G.dist(x,e.p);}   // follows the tangent extension
  return Math.abs(G.surfaceDistance(Sf,x).d);}
const ends=new Map();   // blend node -> [{X,u,v,edge,face}]
for(const f of parsed.nodes.filter(n=>n.type===17)){const cn=f.values.curve&&node.get(f.values.curve);if(!cn||cn.name!=='TRIMMED_CURVE')continue;
  const sp=node.get(cn.values.basis_curve);if(sp.name!=='SP_CURVE')continue;const sn=node.get(sp.values.surface);if(sn.name!=='BLENDED_EDGE')continue;
  const b=bl.get(sn.values.node_id);if(!b)continue;const c2=Nat.build?null:null;
  const e=node.get(f.values.edge),E=M.edges.get(e.values.node_id);if(!E)continue;
  const pc=E.pcurves.find(p=>{let k=p.curve;if(k.type==='trimmed')k=k.basis;return k.type==='spcurve'&&k.surface===b;});if(!pc)continue;let k=pc.curve;if(k.type==='trimmed')k=k.basis;
  for(const [X,t] of [[cn.values.point_1,cn.values.parm_1],[cn.values.point_2,cn.values.parm_2]]){const q=G.curvePoint(k.c2,t);
    if(!ends.has(b.node))ends.set(b.node,[]);ends.get(b.node).push({X,u:q[0],v:q[1],edge:E.id,face:node.get(node.get(f.values.loop).values.face).values.node_id});}}
console.log(file.split('/').pop(),'blends with trimmed SP_CURVE fins',ends.size);
// (1)
const rule=new Map();let conflicts=0;
for(const [bn,L] of ends){const b=bl.get(bn);const votes=[];
  for(const p of L){if(Math.min(Math.abs(p.v),Math.abs(1-p.v))>1e-6)continue;const d=b.surfaces.map(Sf=>dsup(Sf,p.X));
    const on=d[0]<1e-6&&!(d[1]<1e-6)?0:d[1]<1e-6&&!(d[0]<1e-6)?1:null;if(on===null)continue;votes.push(p.v<0.5?on:1-on);}
  const u=[...new Set(votes)];if(u.length>1)conflicts++;rule.set(bn,u.length===1?u[0]:u.length?'conflict':null);
  console.log(' blend',bn,b.blendType,'range',b.range.join(','),'senses',b.senses.join(','),'spineSense',b.spineSense,'sense',b.sense,'| ends',L.length,'| v=0 at support (votes):',JSON.stringify(votes));}
console.log('(1) blends with a v=0 support from the trims:',[...rule.values()].filter(x=>x===0||x===1).length,'conflicting',conflicts,'| at support 0:',[...rule.values()].filter(x=>x===0).length,'at support 1:',[...rule.values()].filter(x=>x===1).length);
// (2)
const t0=Date.now();const list=want==='all'?[...ends.keys()]:want.split(',').map(Number);
for(const bn of list){if(Date.now()-t0>budget){console.log(' budget used, stopping before blend',bn);break;}
  const b=bl.get(bn),L=ends.get(bn);if(!L||L.length<2)continue;if(Math.abs(Math.abs(b.range[0])-Math.abs(b.range[1]))>1e-12)continue;
  const ts=Date.now();let sp;try{sp=Fit.spineOf(b,1e-8).curve;}catch(x){console.log(' blend',bn,'spine failed',x.message);continue;}
  const [a,z]=G.curveRange(sp),NN=20000,cum=[0];let prev=G.curvePoint(sp,a);for(let i=1;i<=NN;i++){const q=G.curvePoint(sp,a+(z-a)*i/NN);cum.push(cum[i-1]+G.dist(q,prev));prev=q;}
  const arc=t=>{const x=(t-a)/(z-a)*NN,i=Math.max(0,Math.min(NN-1,Math.floor(x)));return cum[i]+(cum[i+1]-cum[i])*(x-i);};
  const r=Math.abs(b.range[0]);const rows=[];
  for(const p of L){const pr=G.curveProject(sp,p.X),c=G.curvePoint(sp,pr.t);let phi=NaN;
    try{const P0=Fit.contact(b,0,c,new Map()),P1=Fit.contact(b,1,c,new Map()),ang=(x,y)=>Math.acos(Math.max(-1,Math.min(1,G.dot(G.unit(G.sub(x,c)),G.unit(G.sub(y,c))))));phi=ang(P0,p.X)/ang(P0,P1);}catch(x){}
    rows.push({...p,s:arc(pr.t),phi,pipe:Math.abs(pr.d-r)});}
  const uniq=[];for(const q of rows)if(!uniq.some(w=>Math.abs(w.s-q.s)<1e-7&&Math.abs(w.u-q.u)<1e-9))uniq.push(q);
  let fitTxt='one station only';
  if(uniq.length>=2&&Math.max(...uniq.map(q=>q.s))-Math.min(...uniq.map(q=>q.s))>1e-4){const n=uniq.length,ms=uniq.reduce((x,q)=>x+q.s,0)/n,mu=uniq.reduce((x,q)=>x+q.u,0)/n;
    let sxy=0,sxx=0;for(const q of uniq){sxy+=(q.s-ms)*(q.u-mu);sxx+=(q.s-ms)**2;}const k=sxy/sxx,a0=mu-k*ms;
    fitTxt='u = a + k s over '+n+' points, s '+Math.min(...uniq.map(q=>q.s)).toFixed(4)+'..'+Math.max(...uniq.map(q=>q.s)).toFixed(4)+': k '+k.toFixed(6)+' a '+a0.toExponential(4)+' max residual '+Math.max(...uniq.map(q=>Math.abs(q.u-a0-k*q.s))).toExponential(2)+' m';}
  const flip=rule.get(bn)===1;const vErr=rows.filter(q=>!isNaN(q.phi)).map(q=>Math.abs(q.v-(flip?1-q.phi:q.phi)));
  console.log(' blend',bn,'r',r,'spine ms',Date.now()-ts,'L',cum[NN].toFixed(5),'|',fitTxt,'| v vs',(flip?'1-phi':'phi'),'max |diff|',vErr.length?Math.max(...vErr).toExponential(2):'-','| pipe max',Math.max(...rows.map(q=>q.pipe)).toExponential(1));
  for(const q of rows)console.log('    edge',q.edge,'face',q.face,'u',q.u.toFixed(6),'s',q.s.toFixed(6),'u-s',(q.u-q.s).toExponential(3),'v',q.v.toFixed(5),'phi',isNaN(q.phi)?'-':q.phi.toFixed(5));}
