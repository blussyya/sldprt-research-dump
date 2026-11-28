// shared loader for the disprove scripts. CONV env var picks the converter copy (default: main checkout)
const fs=require('fs');
const DEF='/home/user/solidworks-converters';
function load(file,conv){
  const R=require('path').resolve(__dirname,conv||process.env.CONV||DEF);
  const S=require(R+'/src'),N=require(R+'/src/brep/native');
  const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
  return {M,R,G:require(R+'/src/geom/eval'),Fit:require(R+'/src/brep/fit')};
}
const FACE='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
const BACK='/home/user/sldprt-research-dump/test files online/2013/82981f2a_head_back.sldprt';
module.exports={load,FACE,BACK};
