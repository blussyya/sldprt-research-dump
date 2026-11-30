// How much the exact spine near the T point depends on the 3.4e-11 m gap there: move support 0's
// offset by dr (well inside Parasolid's 1e-8 m) and see where the branch passes the T point.
const E=require('./exact'),L=require('./lib');
const FACE=+(process.argv[2]||2664);
for(const d of [0,-1e-11,-2e-11,-3.36e-11,-4e-11,1e-11,1e-10]){
  const X=E.setup(FACE,{dr:[d,0]}),sp=X.spine,Tp=sp.start.p;
  let minD=Infinity;
  try{const pts=E.march(X,sp.chart[1],L.sub(sp.chart[0],sp.chart[1]),2e-6,(st)=>{const q=L.dist(st.C,Tp);minD=Math.min(minD,q);return q>minD+1e-5||q<1e-9;},
    {hcap:st=>L.dist(st.C,Tp)<3e-5?2e-9:2e-6,maxTurn:0.01});
    let km=0;pts.forEach((s,i)=>{if(L.dist(s.C,Tp)<L.dist(pts[km].C,Tp))km=i;});const inc=pts.slice(0,km+1);
    const at=x=>{const s=inc.slice().reverse().find(s=>L.dist(s.C,Tp)>=x);return s;};
    const base=d===0?null:null;
    console.log(`dr ${d.toExponential(2)} m: closest approach to T ${minD.toExponential(3)} m; contact points at 3, 5, 10 um from T:`,
      [3e-6,5e-6,1e-5].map(x=>{const s=at(x);return s?s.P.map(p=>p.map(v=>v.toFixed(10)).join(',')).join(' | '):'-';}).join(' ;; '));
  }catch(e){console.log('dr',d,'failed',e.message);}
}
