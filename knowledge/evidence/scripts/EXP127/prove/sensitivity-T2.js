// Distance between the exact contact curves of the file's supports and of supports moved by dr
// (support 0's offset), as a function of the distance from the T point. Polylines at <= 2 nm.
const E=require('./exact'),L=require('./lib');
const FACE=+(process.argv[2]||2664);
const curve=d=>{const X=E.setup(FACE,{dr:[d,0]}),sp=X.spine,Tp=sp.start.p;let minD=Infinity;
  const pts=E.march(X,sp.chart[1],L.sub(sp.chart[0],sp.chart[1]),2e-9,(st)=>{const q=L.dist(st.C,Tp);minD=Math.min(minD,q);return q>minD+1e-6||q<1e-9;},{maxTurn:0.01});
  let km=0;pts.forEach((s,i)=>{if(L.dist(s.C,Tp)<L.dist(pts[km].C,Tp))km=i;});return {Tp,inc:pts.slice(0,km+1)};};
const base=curve(0);
const segDist=(q,poly)=>{let b=Infinity;for(let i=0;i+1<poly.length;i++){const a=poly[i],c=poly[i+1],ab=L.sub(c,a),t=Math.max(0,Math.min(1,L.dot(L.sub(q,a),ab)/L.dot(ab,ab)));b=Math.min(b,L.dist(q,L.add(a,L.mul(ab,t))));}return b;};
for(const d of [-1e-11,-3.36e-11,1e-11]){const c=curve(d);
  const out=[];for(const x of [2.5e-6,3e-6,5e-6,1e-5,2e-5,4e-5]){const s=c.inc.slice().reverse().find(s=>L.dist(s.C,c.Tp)>=x);if(!s){out.push('-');continue;}
    out.push(`${(x*1e6).toFixed(1)} um: ${[0,1].map(i=>segDist(s.P[i],base.inc.map(b=>b.P[i])).toExponential(2)).join('/')}`);}
  console.log(`dr ${d.toExponential(2)} m: distance of its contacts (support 0/1) from the file's contact curves at:`,out.join('; '));}
