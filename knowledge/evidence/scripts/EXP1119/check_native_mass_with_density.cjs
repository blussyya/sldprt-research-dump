'use strict';

const fs=require('node:fs'),p=require('node:path'),{createRequire}=require('node:module');
const density=p.resolve(process.argv.pop());
process.env.CHECKED_DENSITY=density;
const src=p.resolve(__dirname,'../EXP1116/check_native_property_core.cjs');
let text=fs.readFileSync(src,'utf8');
function patch(old,now){
 if(text.split(old).length!==2)throw Error('mass verifier changed at '+old);
 text=text.replace(old,()=>now);
}
patch('const codec=',`const material=new Map(JSON.parse(fs.readFileSync(process.env.CHECKED_DENSITY)).filter(r=>r.parameter.length===1)
 .map(r=>[[r.file,r.config,r.massAt-40].join(':'),r.parameter[0]]));
const codec=`);
patch(' if(!W.has(r.file))W.set(r.file,[]);',
 ` if(!material.has([r.file,r.config,r.at].join(':')))continue;
 if(!W.has(r.file))W.set(r.file,[]);`);
patch('const norms=index.map',
 `const density=material.get([hash,q.config,a].join(':')),rho=density.density;
   const mass=P0.volume*rho,massRelative=Math.abs(mass-unknown[5])/unknown[5];
   const rawTensor=index.map(([i,j],k)=>{
     const value=P0.inertia[i][j]*rho,observed=unknown[6+k];
     return {residual:Math.abs(value-observed),
             relative:Math.abs(value)>norm*P0.volume*rho*1e-7?Math.abs(value-observed)/Math.abs(value):null};
   });
   const norms=index.map`);
patch('massPerVolume:ratio,normalizedTensor:norms,',
 `massPerVolume:ratio,densityAt:density.at,densityStream:density.stream,density:rho,
             massRelative,rawTensor,shiftedDensityControl:density.shifted,normalizedTensor:norms,`);
new Function('require','__dirname',text)(createRequire(src),p.dirname(src));
