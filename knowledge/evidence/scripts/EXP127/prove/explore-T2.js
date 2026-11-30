// The exact spine (offsets' intersection) through the region of the T limit, with steps of at
// most 5 nm within 30 um of the T point: closest approach to T and how far the branch turns.
const E=require('./exact'),L=require('./lib');
const FACE=+(process.argv[2]||2664);
const X=E.setup(FACE),sp=X.spine,Tp=sp.start.type==='T'?sp.start.p:sp.end.p,ch=sp.chart;
const mid=ch[3],dir=L.sub(ch[0],mid);
let minD=Infinity,iMin=-1,passed=0;
const pts=E.march(X,mid,dir,2e-5,(st,out)=>{const d=L.dist(st.C,Tp);if(d<minD){minD=d;iMin=out.length-1;}
  if(d>minD+20e-6)return true;return false;},{hcap:st=>L.dist(st.C,Tp)<30e-6?5e-9:Math.max(5e-9,0.05*L.dist(st.C,Tp)),maxTurn:0.01});
console.log('stations',pts.length,'stopped',pts.stopped||'-','closest approach to T',minD.toExponential(4),'m at station',iMin);
const t0=pts[Math.max(0,iMin-1)];
// tangent turn: compare the chord direction 20 um before and 20 um after closest approach
const at=d0=>{for(let i=iMin;i>=0;i--)if(L.dist(pts[i].C,Tp)>=d0)return pts[i];return pts[0];};
const af=d0=>{for(let i=iMin;i<pts.length;i++)if(L.dist(pts[i].C,Tp)>=d0)return pts[i];return pts[pts.length-1];};
for(const d0 of [1e-6,2.3e-6,5e-6,1e-5,2e-5]){const a=at(d0),b=af(d0);
  console.log('dT',d0.toExponential(1),'incoming tangent . outgoing tangent',L.dot(a.tan,b.tan).toFixed(6),'turn (deg)',(Math.acos(Math.min(1,Math.abs(L.dot(a.tan,b.tan))))*180/Math.PI).toFixed(2),
    'incoming chord to T angle (deg)',(Math.acos(Math.min(1,Math.abs(L.dot(a.tan,L.unit(L.sub(Tp,a.C))))))*180/Math.PI).toFixed(2));}
const c=pts[iMin];console.log('closest station: normals angle',Math.acos(Math.min(1,L.dot(c.n[0],c.n[1]))).toExponential(3),'contact gap',L.dist(c.P[0],c.P[1]).toExponential(3),'res',c.res.toExponential(1));
// does the incoming branch's tangent, extended, pass through T? distance from T to the incoming tangent line at 20 um
const a=at(2e-5);const w=L.sub(Tp,a.C);console.log('T off the incoming tangent line at 20 um:',L.norm(L.sub(w,L.mul(a.tan,L.dot(w,a.tan)))).toExponential(3),'m');
