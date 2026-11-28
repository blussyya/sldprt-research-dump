// load a converter copy's src/geom/eval.js with its private bsplineNewton / bsplineProject1 exported too
const fs=require('fs'),path=require('path'),Module=require('module');
module.exports=function(conv){
  const f=path.resolve(__dirname,conv,'src/geom/eval.js');
  let src=fs.readFileSync(f,'utf8');
  if(!src.includes('return {add,sub,'))throw Error('export line not found');
  src=src.replace('return {add,sub,','return {bsplineNewton,bsplineProject1,add,sub,');
  const m=new Module(f+'#x');m.filename=f;m.paths=Module._nodeModulePaths(path.dirname(f));m._compile(src,f);return m.exports;
};
