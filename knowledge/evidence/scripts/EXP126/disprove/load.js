// Parse f666f342 and build the native model with a given converter tree (R).
const fs=require('fs');
const F=process.env.PART||'/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
module.exports=(R)=>{R=R||'/home/user/solidworks-converters';
  const parsed=require(R+'/src').readBrep(fs.readFileSync(F)).parsed;
  const N=require(R+'/src/brep/native').build(parsed);
  return {N,parsed,face:id=>N.faces.find(x=>x.id===id),R};};
