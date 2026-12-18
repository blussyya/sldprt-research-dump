'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const file=path.resolve(__dirname,'../EXP790/replay_template_cylinders.cjs');
let body=fs.readFileSync(file,'utf8');
function replace(from,to){
 if(body.split(from).length!==2)throw Error('template replay source changed');
 body=body.replace(from,()=>to);
}
replace("new Map([['636b653d',[12000,.001905]],['f6facc43',[18000,.2032]],['86514282',[14000,.0019]]])",
        "new Map([['86514282',[14000,.0019]]])");
replace('return {hits,radii:',
        "return {axes:[...groups].map(([key,R])=>[JSON.parse(key),[...R].sort((a,b)=>a-b)]),hits,radii:");
vm.compileFunction(body,['require'],{filename:file})(require('node:module').createRequire(file));
