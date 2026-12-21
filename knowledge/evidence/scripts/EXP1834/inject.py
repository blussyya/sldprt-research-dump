from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
k='   codes.push({ruling,surface:'
assert s.count(k)==1
s=s.replace(k,'''   const sweepResidual=code(n,'surface_form')[1]===11&&ruling[1].clamped&&!ruling[1].translation?(()=>{
     assert(ruling[1].equalWeights&&ruling[1].globalWeightRatio);
     const a=axes[0], knots=a.K.v.slice(0,a.nk).flatMap((v,j)=>Array(a.M.v[j]).fill(v));
     return {p:a.p,n:a.nc,periodic:a.periodic,knots,profiles:Array.from({length:a.nc},
       (_,i)=>[homogeneous(i,0).map(String),homogeneous(i,1).map(String)])};
   })():null;
'''+k.replace('{ruling,','{ruling,sweepResidual,'))
print(s,end='')
