// Quick check of the crease-support station solver on face 13093 at Parasolid's spine chart points.
const E=require('./exact'),L=require('./lib');
const X=E.setup(13093),ch=X.spine.chart;
console.log('k0',X.k0,'kC',X.kC,'kA',X.kA,'r',X.r);
for(let i=0;i<ch.length;i++){const q=ch[i],T=L.unit(L.sub(ch[Math.min(ch.length-1,i+1)],ch[Math.max(0,i-1)]));
  const st=X.station(X.seed(q),q,T);
  console.log('chart',i,'|C-chart|',L.dist(st.C,q).toExponential(3),'res',st.res.toExponential(1),'|C-P0|-r',(L.dist(st.C,st.P[0])-X.r).toExponential(2),'|C-K|-r',(L.dist(st.C,st.P[1])-X.r).toExponential(2),'(C-K).tK',L.dot(L.sub(st.C,st.K),st.tK).toExponential(2));}
