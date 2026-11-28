// Survey the chain under blend 15483: its blend support 15482 and spine surface 15480, down to B-surface 15500.
const R='/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
const desc=(s,d=0)=>{if(!s)return 'null';let o=s.type+(s.node||'');
  if(s.type==='offset')o+='('+desc(s.basis,d+1)+' d='+s.d+')';
  if(s.type==='bspline')o+='['+s.ctrl.length+'x'+s.ctrl[0].length+']';
  if(s.type==='blend'&&d<4){let sp=s.spine;if(sp.type==='trimmed')sp=sp.basis;o+='{r='+s.range+' sup='+s.surfaces.map(x=>desc(x,d+1)).join(' ; ')+' spine='+sp.type+(sp.type==='intersection'?'('+sp.surfaces.map(x=>desc(x,d+1)).join(' x ')+')':'')+'}';}
  return o;};
const b=M.faces.find(f=>f.id===13093).surface;
console.log(desc(b));
