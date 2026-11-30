// Split the row distances measured by measure.js (<fit>.rows.json) by where on the converter's own
// fitted spine each sample sits: its spine parameter t and that spine point's distance from T.
const L=require('./lib'),fs=require('fs'),E=require('./exact');
const FACE=+process.argv[2],fit=JSON.parse(fs.readFileSync(process.argv[3])),J=JSON.parse(fs.readFileSync(process.argv[3].replace(/\.json$/,'.rows.json'))),rows=J.rows||J;
const X=E.setup(FACE),sp=X.spine,Tl=[sp.start,sp.end].find(q=>q&&q.type==='T'),Tp=Tl&&Tl.p,c=fit.spine.curve,[a,b]=fit.uRange;
function cpt(t){const p=c.degree,U=c.knots,n=c.ctrl.length;const k=L.findSpan(n,p,U,t),{N}=L.ders1(k,t,p,U);let P=[0,0,0],W=0;
  for(let j=0;j<=p;j++){const i=k-p+j,w=c.weights?c.weights[i]:1;P=L.add(P,L.mul(c.ctrl[i],N[j]*w));W+=N[j]*w;}return L.mul(P,1/W);}
const e3=x=>x.toExponential(3);
console.log(`fit ${fit.head} face ${FACE}: reported error ${e3(fit.error)} m`);
for(const {vb,recs} of rows){
  const R=recs.map(r=>{const t=a+r.u*(b-a);return {...r,t,dY:Tp?L.dist(cpt(t),Tp):Infinity};});
  const show=(name,g)=>{if(!g.length){console.log(`  row v=${vb} ${name}: no samples`);return;}const m=g.reduce((p,q)=>q.d>p.d?q:p);
    console.log(`  row v=${vb} ${name}: ${g.length} samples, max ${e3(m.d)} m at t=${e3(m.t)} (fitted spine point ${e3(m.dY)} m from T), over 1e-8: ${g.filter(x=>x.d>1e-8).length}`);};
  show('all',R);
  if(process.argv[4]){const uf=+process.argv[4];show(`u <= ${uf} (inside the face's vertices)`,R.filter(x=>x.u<=uf));show(`u > ${uf} (past the face's far vertex)`,R.filter(x=>x.u>uf));
    if(Tp)show(`t >= 5e-4 and u <= ${uf}`,R.filter(x=>x.t>=5e-4&&x.u<=uf));}
  if(Tp){show('t < 5e-4',R.filter(x=>x.t<5e-4));show('t >= 5e-4',R.filter(x=>x.t>=5e-4));
    show('fitted spine point <= 2.3 um from T',R.filter(x=>x.dY<=2.3e-6));show('fitted spine point > 2.3 um from T',R.filter(x=>x.dY>2.3e-6));
    // where the rows first stay under the bar for good
    const s=R.slice().sort((p,q)=>p.t-q.t);let last=-1;s.forEach((x,i)=>{if(x.d>1e-8)last=i;});
    console.log(`  row v=${vb}: last sample over 1e-8 at t=${last>=0?e3(s[last].t):'-'} (fitted spine point ${last>=0?e3(s[last].dY):'-'} m from T); all samples after it under the bar`);}
}
if(J.radial){const R=J.radial.map(x=>({...x,t:a+x.u*(b-a)}));
  for(const [name,g] of [['radial, t < 5e-4',R.filter(x=>x.t<5e-4)],['radial, t >= 5e-4',R.filter(x=>x.t>=5e-4)]]){if(!g.length)continue;const m=g.reduce((p,q)=>q.d>p.d?q:p);
    console.log(`  ${name}: ${g.length} samples, max ${e3(m.d)} m at t=${e3(m.t)} v=${m.v}, over 1e-8: ${g.filter(x=>x.d>1e-8).length}`);}}
