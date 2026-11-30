// How the exact spine of a face behaves as it reaches its T limit: march from the middle of
// Parasolid's chart towards the T point, steps shrinking with the distance to it.
const E=require('./exact'),L=require('./lib');
const FACE=+(process.argv[2]||2664);
const X=E.setup(FACE),sp=X.spine,Tp=sp.start.type==='T'?sp.start.p:sp.end.p,ch=sp.chart;
const mid=ch[3],dir=L.sub(ch[0],mid);
const t0=Date.now();
const pts=E.march(X,mid,dir,2e-5,(st)=>L.dist(st.C,Tp)<2e-11,{hcap:st=>Math.max(1e-13,0.05*L.dist(st.C,Tp)),maxTurn:0.05});
console.log('stations',pts.length,'stopped',pts.stopped||'-','seconds',(Date.now()-t0)/1000);
let next=1e-3;
for(let i=0;i<pts.length;i++){const st=pts[i],d=L.dist(st.C,Tp);
  if(d<=next||i===pts.length-1){next=d/2;const ang=Math.acos(Math.min(1,L.dot(st.n[0],st.n[1])));
    console.log('dT',d.toExponential(3),'normals angle',ang.toExponential(3),'tan.(T-C)/|T-C|',L.dot(st.tan,L.unit(L.sub(Tp,st.C))).toFixed(9),'contact gap |P0-P1|',L.dist(st.P[0],st.P[1]).toExponential(3),'res',st.res.toExponential(1),'params',st.x.map(q=>q.toFixed(8)).join(','));}}
