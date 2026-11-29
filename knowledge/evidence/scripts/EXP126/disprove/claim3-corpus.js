// Corpus scan for Parasolid chart points whose foot on a B-surface (the basis of an offset, or the
// surface itself) lies past a corner of its knot range under S + Su a + Sv b + Suv a b. For each
// such point: the residual on that rule, and the parametric residual on S + Su a + Sv b (Gauss-Newton
// on |O(u,v) - X| from the same foot, so a fold elsewhere can't decide it). Points past one edge
// only are counted as a control (the two rules agree there).
//   node claim3-corpus.js <list of .sldprt files> > out
const g=require('./geo'),fs=require('fs');
const R='/home/user/solidworks-converters',read=require(R+'/src').readBrep,build=require(R+'/src/brep/native').build;
function lmOffset(b,s,X,u,v,mode){const [[u0,u1],[v0,v1]]=g.range(b),hu=1e-7*(u1-u0),hv=1e-7*(v1-v0);let best=Infinity;
  for(let it=0;it<80;it++){const O=p=>g.offsetEval(b,s,p[0],p[1],mode).p,o=O([u,v]),r=g.sub(o,X);best=Math.min(best,g.norm(r));
    const Ju=g.mul(g.sub(O([u+hu,v]),O([u-hu,v])),1/(2*hu)),Jv=g.mul(g.sub(O([u,v+hv]),O([u,v-hv])),1/(2*hv));
    const a=g.dot(Ju,Ju),bb=g.dot(Ju,Jv),c=g.dot(Jv,Jv),x=g.dot(r,Ju),y=g.dot(r,Jv),D=a*c-bb*bb;if(!D)break;
    const du=-(c*x-bb*y)/D,dv=-(a*y-bb*x)/D;u+=du;v+=dv;if(Math.abs(du)<1e-16*(u1-u0)&&Math.abs(dv)<1e-16*(v1-v0))break;}
  return Math.min(best,g.dist(g.offsetEval(b,s,u,v,mode).p,X));}
const files=fs.readFileSync(process.argv[2],'utf8').split('\n').filter(Boolean);
const tally={in:0,u:0,v:0,corner:0,fail:0},corner=[],edgeMax={ab:0,noab:0};
for(const F of files){let N;try{N=build(read(fs.readFileSync(F)).parsed);}catch(e){console.log('skip',F,e.message);continue;}
  const curves=new Set();
  const add=c=>{if(c&&c.type==='trimmed')c=c.basis;if(c&&c.type==='intersection')curves.add(c);};
  for(const e of N.edges.values()){add(e.curve);for(const p of e.pcurves||[])add(p.curve);}
  const blends=new Set();const walk=s=>{if(!s||blends.has(s))return;if(s.type==='blend'){blends.add(s);add(s.spine);s.surfaces.forEach(walk);}if(s.type==='offset')walk(s.basis);if(s.type==='blendBound')walk(s.blend);};
  for(const f of N.faces)walk(f.surface);
  for(const c of curves){for(const S of c.surfaces){const b=S.type==='bspline'?S:S.type==='offset'&&S.basis.type==='bspline'?S.basis:null;if(!b)continue;const d=S.type==='offset'?S.d:0;
    const pts=[...c.chart];for(const l of [c.start,c.end])if(l)pts.push(...l.hvec.slice(0,1));
    for(const X of pts){let f;try{f=g.footS(b,X,'ab',null,0.6);}catch(e){tally.fail++;continue;}
      const res=Math.abs(f.d-Math.abs(d));if(res>1e-7){tally.fail++;continue;}  // not the right foot (or another surface's point)
      const reg=f.out||'in';tally[reg]++;
      if(reg==='u'||reg==='v'){edgeMax.ab=Math.max(edgeMax.ab,res);}
      if(reg==='corner'){const s=Math.sign(f.signed)*Math.abs(d);const pAb=g.dist(g.offsetEval(b,s,f.u,f.v,'ab').p,X),pNo=lmOffset(b,s,X,f.u,f.v,'noab');
        const [[u0,u1],[v0,v1]]=g.range(b),a=f.u<u0?f.u-u0:f.u>u1?f.u-u1:0,bv=f.v<v0?f.v-v0:f.v>v1?f.v-v1:0;
        corner.push({F:F.split('/').pop(),curve:c.node,surf:b.node,ab:pAb,noab:pNo,a:a/(u1-u0),b:bv/(v1-v0)});}}}}
  console.log(F.split('/').pop(),'curves',curves.size,JSON.stringify(tally),'corner points so far',corner.length);}
console.log('edge-region points: max residual on the tangent extension',edgeMax.ab.toExponential(2));
console.log('corner points:',corner.length);for(const c of corner)console.log(' ',c.F,'curve',c.curve,'surf',c.surf,'a,b (fraction of range)',c.a.toExponential(2),c.b.toExponential(2),'on ab',c.ab.toExponential(2),'on noab (parametric)',c.noab.toExponential(2));
