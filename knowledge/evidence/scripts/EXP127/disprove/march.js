// March the exact spine of a blend face with the own solver, from a start station towards the
// other end, and save the stations (centre, contacts, support parameters).
// usage: node march.js <converter root> <part> <faceId> <out.json> <from: L|T|chartK> <towards: T|L> [hmax]
const fs=require('fs');const [R,part,fid,outp,from,towards,hmaxS]=process.argv.slice(2);
const {readBrep}=require(R+'/src');const N=require(R+'/src/brep/native').build(readBrep(fs.readFileSync(part)).parsed);
const {dist,sub,add,mul,dot,cross,norm,unit}=require('./nurbs');const {blendSolver}=require('./exact');
const f=N.faces.find(x=>x.id===+fid),b=f.surface,r=Math.abs(b.range[0]);let sp=b.spine;if(sp.type==='trimmed')sp=sp.basis;
const a=JSON.parse(fs.readFileSync(`/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/out/signs-${fid}.json`));
const Sv=blendSolver(b.surfaces,r,a);
const lim=k=>k==='start'?sp.start:k==='end'?sp.end:k==='L'?[sp.start,sp.end].find(x=>x&&x.type!=='T'):[sp.start,sp.end].find(x=>x&&x.type==='T');
const P0=from.startsWith('chart')?sp.chart[+from.slice(5)]:lim(from).p,goal=['L','T','start','end'].includes(towards)?lim(towards).p:null;
// first station: the plane through P0 normal to the direction to the nearest chart point that leads away
const ci=sp.chart.map((q,i)=>[dist(q,P0),i]).sort((x,y)=>x[0]-y[0]);
let dir=goal?unit(sub(goal,P0)):unit(sub(sp.chart[1],sp.chart[0]));
let B=Sv.ball(P0,dir);
console.log('start res',B.res.toExponential(2),'|c-start|',dist(B.c,P0).toExponential(3));
const tan=B=>{const n0=B.n[0],n1=B.n[1];return n0&&n1?unit(cross(n0,n1)):null;};
let T=tan(B);if(dot(T,dir)<0)T=mul(T,-1);
const hmax=+(hmaxS||2e-5);let h=hmax/8,s=0;const st=[];
const ang=B=>B.n[0]&&B.n[1]?Math.acos(Math.min(1,dot(B.n[0],B.n[1]))):null;
const push=B=>st.push({s,c:B.c,P:B.P,x:B.x,res:B.res,ang:ang(B),out:B.out});
push(B);
for(let k=0;k<200000;k++){
  if(goal&&dist(B.c,goal)<h*0.5)break;
  let Y,ok=false;
  for(;;){const g=add(B.c,mul(T,h));Y=Sv.ballSt(c=>dot(sub(c,g),T),B.x);
    const T2=tan(Y);const step=dist(Y.c,B.c);
    ok=Y.res<1e-14&&T2&&Math.abs(step-h)<0.2*h&&Math.abs(dot(T2,T))>Math.cos(3*Math.PI/180);
    if(ok||h<1e-12)break;h/=2;}
  if(!ok){console.log('stopped: h',h.toExponential(2),'res',Y.res.toExponential(2),'at s',s.toExponential(6));break;}
  let T2=tan(Y);if(dot(T2,T)<0)T2=mul(T2,-1);
  s+=dist(Y.c,B.c);B=Y;T=T2;push(B);
  h=Math.min(h*1.5,hmax);
  // closer to a tangency the step follows the angle between the normals
  if(B.n[0]&&B.n[1])h=Math.min(h,Math.max(1e-11,ang(B)*2e-3));
}
fs.writeFileSync(outp,JSON.stringify({face:+fid,from,towards,stations:st}));
const L=st[st.length-1];console.log('stations',st.length,'length',s.toExponential(6),'last ang',L.ang&&L.ang.toExponential(3),'last c',L.c.map(x=>x.toFixed(9)).join(','),'|last c - goal|',goal?dist(L.c,goal).toExponential(3):'');
for(const k of [0,1,2,3,5,10,20,50,100].map(x=>st.length-1-x).filter(x=>x>=0))console.log(' tail',k,'s',st[k].s.toExponential(6),'ang',st[k].ang&&st[k].ang.toExponential(3),'|P0-P1|',dist(st[k].P[0],st[k].P[1]).toExponential(3),'res',st[k].res.toExponential(1));
