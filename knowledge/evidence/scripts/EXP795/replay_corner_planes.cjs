'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const file=path.resolve(__dirname,'../EXP790/replay_template_cylinders.cjs');
let body=fs.readFileSync(file,'utf8');
const change=(a,b)=>{if(body.split(a).length!==2) throw Error(a);body=body.replace(a,()=>b);};
change("new Map([['636b653d',[12000,.001905]],['f6facc43',[18000,.2032]],['86514282',[14000,.0019]]])", "new Map([['86514282',[14000,.0019]]])");
change('const groups=new Map(),values=new Map(),hits=[];', 'const groups=new Map(),values=new Map(),hits=[],trims=[],planes=[];');
change('if(!owner)continue;', `if(!owner)continue;
  if(Math.abs(S.values.radius-.0019)<=1e-9||Math.abs(S.values.radius-.0029)<=1e-9){
   const loops=[];
   let l=v.values.loop;
   while(l){
    const L=N.get(l),start=L.values.fin,fins=[];
    let f=start;
    do{
     const F=N.get(f),V=N.get(F.values.vertex),E=N.get(F.values.edge),C=N.get(E?.values?.curve);
     const a=N.get(F.values.other),n=N.get(N.get(a?.values?.loop)?.values?.face),ns=N.get(n?.values?.surface);
     const xyz=N.get(V.values.point).values.pvec;
     if(!xyz)throw Error('missing vertex');
     fins.push([f,V.index,xyz,C?.type??0,ns?.type??0,ns?.values?.pvec,ns?.values?.axis??ns?.values?.normal,n?.index,F.values.sense]);
     f=F.values.forward;if(fins.length>1000)throw Error('bad loop');
    }while(f!==start);
    loops.push(fins);l=L.values.next;if(loops.length>1000)throw Error('bad loops');
   }
   trims.push([v.index,S.values.pvec,S.values.axis,S.values.radius,loops]);
  }`);
change('if(S?.type!==51)continue;', `if(S?.type===50){
   const pts=[];
   for(let l=v.values.loop;l;l=N.get(l).values.next){
    const first=N.get(l).values.fin;let k=first,guard=0;
    do{
     const F=N.get(k),V=N.get(F.values.vertex),pt=N.get(V.values.point).values.pvec;
     pts.push(pt);
     k=F.values.forward;if(++guard>1000)throw Error('bad planar loop');
    }while(k!==first);
   }
   planes.push([v.index,S.values.pvec,S.values.normal,pts]);
  }
  if(S?.type!==51)continue;`);
change('return {hits,radii:', 'return {planes,trims,hits,radii:');
vm.compileFunction(body,['require'],{filename:file})(require('node:module').createRequire(file));
