// Make an instrumented copy of a commit's converter: counts bsplineNewton calls (plain/free, null
// results, last spatial step before giving up) and bsplineProject calls (with/without a guess) per
// surface node. Only adds counting; the arithmetic is untouched.
// usage: node make_instr.js conv-<commit>   -> conv-<commit>-instr
const fs=require('fs'),path=require('path'),cp=require('child_process');
const src=path.resolve(process.argv[2]),dst=src+'-instr';
cp.execSync(`rm -rf "${dst}" && cp -r "${src}" "${dst}"`);
const f=path.join(dst,'src/geom/eval.js');let t=fs.readFileSync(f,'utf8');
const rep=(a,b)=>{if(t.split(a).length!==2)throw Error('patch anchor not unique: '+a);t=t.replace(a,b);};
rep('function bsplineNewton(s,p,u,v,free){',
 'function bsplineNewton(s,p,u,v,free){globalThis.__lastStep=null;const __r=bsplineNewton__(s,p,u,v,free);if(globalThis.__C)globalThis.__C.newton(s,p,u,v,free,__r,globalThis.__lastStep);return __r;}\nfunction bsplineNewton__(s,p,u,v,free){');
rep('nv2=free?v+sv:keepIn(v0,v1,v+sv,wrapsV(s));',
 'nv2=free?v+sv:keepIn(v0,v1,v+sv,wrapsV(s));globalThis.__lastStep={it,m:norm(add(mul(e.du,su),mul(e.dv,sv))),su,sv,u,v};');
rep('function bsplineProject(s,p,guess){','function bsplineProject(s,p,guess){if(globalThis.__C)globalThis.__C.project(s,guess);');
fs.writeFileSync(f,t);console.log('wrote',f);
