// Claim 3: chart points past a corner of a B-surface's knot range lie on the offset of the
// extension S + Su a + Sv b + Suv a b and not on S + Su a + Sv b.
// For every INTERSECTION curve in the part whose surfaces are B-surfaces or offsets of them, each
// chart point (and limit point) gets its foot on each basis under three extension rules; the
// residual is |unsigned distance - |offset||. Control: the points whose foot is inside the range
// (all three rules agree there), and points past one edge only.
const g=require('./geo'),L=require('./load')();
const N=L.N;
const seen=new Set(),rows=[];
const curves=[];
for(const e of N.edges.values()){let c=e.curve;if(c.type==='trimmed')c=c.basis;curves.push(c);}
for(const f of N.faces){const s=f.surface;if(s.type==='blend'){let c=s.spine;if(c.type==='trimmed')c=c.basis;curves.push(c);
  for(const q of s.surfaces)if(q.type==='blend'){let k=q.spine;if(k.type==='trimmed')k=k.basis;curves.push(k);}}}
const only=process.argv[2]?process.argv[2].split(',').map(Number):null;
for(const c of curves){if(c.type!=='intersection'||seen.has(c))continue;seen.add(c);
  if(only&&!only.includes(c.node))continue;
  const sur=c.surfaces.map(s=>s.type==='bspline'?{b:s,d:0}:s.type==='offset'&&s.basis.type==='bspline'?{b:s.basis,d:s.d}:null);
  if(sur.some(x=>!x))continue;
  const pts=c.chart.map((p,i)=>({p,tag:'chart'+i}));
  for(const [k,l] of [['start',c.start],['end',c.end]])if(l)l.hvec.forEach((p,i)=>pts.push({p,tag:k+l.type+i}));
  for(const P of pts){
    for(let si=0;si<2;si++){const {b,d}=sur[si];
      const out={};
      let seed=null;
      for(const mode of ['ab','noab','poly']){
        // seed each rule with the 'ab' foot, and also try a fresh grid with padding; keep the nearer
        let f1=g.footS(b,P.p,mode,null,0.6);
        if(seed){const f2=g.footS(b,P.p,mode,{u:seed.u,v:seed.v},0);if(f2.d<f1.d)f1=f2;}
        if(!seed)seed=f1;
        out[mode]={res:Math.abs(f1.d-Math.abs(d)),signed:f1.signed,u:f1.u,v:f1.v,lat:f1.lat,region:f1.out||'in'};}
      rows.push({curve:c.node,pt:P.tag,surf:b.node,d,region:out.ab.region,ab:out.ab.res,noab:out.noab.res,poly:out.poly.res,sideAb:Math.sign(out.ab.signed)*Math.sign(d||1),u:out.ab.u,v:out.ab.v,lat:out.ab.lat});
    }}
}
const fmt=x=>x.toExponential(2);
if(only)for(const r of rows)console.log(r.curve,r.pt,'surf',r.surf,'d',r.d,'region',r.region,'u',r.u.toFixed(6),'v',r.v.toFixed(6),'ab',fmt(r.ab),'noab',fmt(r.noab),'poly',fmt(r.poly),'lat',fmt(r.lat));
const by=k=>{const m={};for(const r of rows){(m[r[k]]=m[r[k]]||[]).push(r);}return m;};
const R=by('region');
for(const [reg,rs] of Object.entries(R)){const mx=m=>Math.max(...rs.map(r=>r[m]));
  const med=m=>{const a=rs.map(r=>r[m]).sort((x,y)=>x-y);return a[a.length>>1];};
  console.log('region',reg,'n',rs.length,'max ab',fmt(mx('ab')),'max noab',fmt(mx('noab')),'max poly',fmt(mx('poly')),'median ab',fmt(med('ab')),'median noab',fmt(med('noab')),'median poly',fmt(med('poly')));}
const corner=rows.filter(r=>r.region==='corner');
console.log('corner points:');for(const r of corner)console.log(' curve',r.curve,r.pt,'surf',r.surf,'u',r.u.toFixed(5),'v',r.v.toFixed(5),'ab',fmt(r.ab),'noab',fmt(r.noab),'poly',fmt(r.poly),'lat',fmt(r.lat));
require('fs').writeFileSync(__dirname+'/claim3-charts.json',JSON.stringify(rows));
