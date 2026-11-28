// Part B, offset 6329: area scale and |Ou|/|Su| with one-sided u differences (so both points are inside
// the u range and the converter's twist extension applies), across u and v down to edge 6075's end;
// and the chord between the offset's u=0 and u=1 lines, to see how the face's sides meet at vertex 6150.
// Control: c4's cylinder check (area scale 1 + d/r) passed with the same differencing.
const R='/home/user/solidworks-converters';
const S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2015/0739c559_[HEAD-COVR-MIL1-COMN-00] Facemask & Mouthguard (Master).SLDPRT';
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
const off=M.faces.map(f=>f.surface).find(s=>s.node===6329),bas=off.basis,[[u0,u1],[v0,v1]]=G.surfaceRange(bas);
const P=(s,u,v)=>G.surfaceEval(s,u,v).p;
const du=(s,u,v)=>{const h=1e-6;return u+h<=u1?G.mul(G.sub(P(s,u+h,v),P(s,u,v)),1/h):G.mul(G.sub(P(s,u,v),P(s,u-h,v)),1/h);};
const dv=(s,u,v)=>{const h=1e-9;return G.mul(G.sub(P(s,u,v+h),P(s,u,v-h)),1/(2*h));};
const v6150=M.vertices.get(6150).p;
for(const v of [v1,(v0+v1)/2,v0,0.0072,0.007122,0.0071,0.0070404]){const row=['v',v.toFixed(7),v<v0?'ext':'   '];
  for(const u of [0,0.25,0.5,0.75,1]){const ou=du(off,u,v),su=du(bas,u,v),a=G.norm(G.cross(ou,dv(off,u,v)))/G.norm(G.cross(su,dv(bas,u,v)));
    row.push('u'+u+': |Ou|/|Su| '+(G.norm(ou)/G.norm(su)).toFixed(3)+' area '+a.toFixed(3));}
  row.push('| chord O(0,v)-O(1,v) '+(G.dist(P(off,0,v),P(off,1,v))*1e3).toFixed(4)+'mm; O(0,v) to 6150 '+(G.dist(P(off,0,v),v6150)*1e3).toFixed(4)+'mm; O(1,v) to 6150 '+(G.dist(P(off,1,v),v6150)*1e3).toFixed(4)+'mm');
  console.log(row.join(' '));}
