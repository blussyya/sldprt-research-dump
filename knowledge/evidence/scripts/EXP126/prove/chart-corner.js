// Claim 3: where do Parasolid's chart points of the spines of blends 4584 (face 2664) and 15904
// (face 13194) lie on the offsets their INTERSECTION curve names, past the supports' knot ranges?
// For each chart point (and the curve's limit points) and each of the two offsets, the nearest
// point of the parametric offset S + d n under the two corner models ('bilinear' S+Su a+Sv b+Suv ab,
// 'plane' S+Su a+Sv b), with d's sign along the natural normal found from the data (both tried).
// Control: the same chart points' distance with the wrong sign (must be ~2d = 4e-3 m), and points
// built to be exactly |d| from the surface inside the range (must be ~0).
// usage: node chart-corner.js <converter root>
'use strict';
const R=process.argv[2]||'/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/prove126-ddbfd8f';
const F=require('./ref');
const N=F.load(R);
const fmt=x=>x.toExponential(2);
for(const fid of [2664,13194]){
  const b=N.faces.find(f=>f.id===fid).surface,sp=b.spine.type==='trimmed'?b.spine.basis:b.spine;
  console.log(`\n=== face ${fid} blend ${b.node}, spine intersection ${sp.node}: ${sp.chart.length} chart points`);
  const pts=sp.chart.map((p,i)=>['chart'+i,p]);if(sp.start)pts.push(['start '+sp.start.type,sp.start.p]);if(sp.end)pts.push(['end '+sp.end.type,sp.end.p]);
  for(const O of sp.surfaces){
    const s=O.basis,[u0,u1,v0,v1]=F.range(s);
    // sign along the natural normal: the sign that puts chart point 3 on the offset
    const trial=[+1,-1].map(sg=>({sg,d:F.nearOff(s,sg*O.d,sp.chart[3],'bilinear',{pad:1}).d}));trial.sort((a,b)=>a.d-b.d);
    const sg=trial[0].sg;
    console.log(` offset ${O.node} (d ${O.d}, sense ${O.sense}) of bspline ${s.node} (sense ${s.sense}) range u[${u0},${u1}] v[${v0},${v1}]`);
    console.log(`   sign along natural normal: ${sg>0?'+':'-'} (chart3 at ${fmt(trial[0].d)} m; the other sign ${fmt(trial[1].d)} m)`);
    for(const [name,X] of pts){
      const rb=F.nearOff(s,sg*O.d,X,'bilinear',{pad:1}),rp=F.nearOff(s,sg*O.d,X,'plane',{pad:1});
      const a=rb.u<u0?rb.u-u0:rb.u>u1?rb.u-u1:0,bb=rb.v<v0?rb.v-v0:rb.v>v1?rb.v-v1:0;
      console.log(`   ${name.padEnd(9)} foot u ${rb.u.toFixed(6)} v ${rb.v.toFixed(6)} past range a ${a.toExponential(2)} b ${bb.toExponential(2)} (${['inside','past an edge','past a corner'][rb.out]}) | bilinear ${fmt(rb.d)} m | plane ${fmt(rp.d)} m`);}
    // control: points built |d| off the surface at interior parameters
    let worst=0;for(let k=0;k<20;k++){const u=u0+(u1-u0)*(k+0.5)/20,v=v0+(v1-v0)*((k*7)%20+0.5)/20,X=F.off(s,sg*O.d,u,v).p;worst=Math.max(worst,F.nearOff(s,sg*O.d,X,'bilinear',{pad:0.2}).d);}
    console.log(`   control: 20 points built exactly ${Math.abs(O.d)} m off inside the range: worst ${fmt(worst)} m`);
  }
}
