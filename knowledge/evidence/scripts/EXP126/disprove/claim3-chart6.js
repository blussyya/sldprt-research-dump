// Where is the foot of spine 5689's chart6 (= its end L) on basis 4589 under each extension rule?
// And is the point on the offset of the 'noab' extension parametrically (X = E + d n at some (u,v))?
const g=require('./geo'),L=require('./load')();
const b=L.face(2664).surface,sp=b.spine,S=sp.surfaces[0].basis,d=sp.surfaces[0].d,X=sp.chart[6];
console.log('basis',S.node,'range',JSON.stringify(g.range(S)),'d',d);
for(const mode of ['ab','noab','poly']){
  // all local minima from a padded grid
  const [[u0,u1],[v0,v1]]=g.range(S),mins=[];
  for(let i=0;i<=40;i++)for(let j=0;j<=40;j++){const u=u0-3+(u1-u0+6)*i/40,v=v0-0.02+(v1-v0+0.04)*j/40;
    const f=g.footS(S,X,mode,{u,v},0);if(!mins.some(m=>Math.abs(m.u-f.u)<1e-6&&Math.abs(m.v-f.v)<1e-6))mins.push(f);}
  mins.sort((a,c)=>a.d-c.d);
  console.log(mode,'critical points found:',mins.slice(0,6).map(m=>`u=${m.u.toFixed(6)} v=${m.v.toFixed(6)} region=${m.out||'in'} dist-|d|=${(m.d-Math.abs(d)).toExponential(2)} lateral=${m.lat.toExponential(1)}`).join('\n   '));
}
// parametric check: X - (E + d n) at the 'ab' foot, evaluated with the noab rule
const f=g.footS(S,X,'ab',null,0.6);
for(const mode of ['ab','noab']){const o=g.offsetEval(S,d,f.u,f.v,mode);console.log('at the ab foot, |X - offset point| with',mode,':',g.dist(o.p,X).toExponential(2));}
