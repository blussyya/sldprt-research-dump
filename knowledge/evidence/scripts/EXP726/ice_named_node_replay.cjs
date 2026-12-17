'use strict';
const fs=require('node:fs');
const {createRequire}=require('node:module');
const vm=require('node:vm');
const path=require.resolve('../EXP725/counted_profile_trim_list.cjs');
let source=fs.readFileSync(path,'utf8');
const after="source=source.replace(anchor,patch);";
if(source.split(after).length!==2)throw Error('profile trim reader anchor');
const reader="const previousICE=READ.moICE_c;\nREAD.moICE_c=(r,o)=>{\n if(!r.lastTypedProfile||r.lastTypedProfile[3]!==o.at){\n  if(previousICE)return previousICE(r,o);\n  throw Error('ICE outside the checked typed profile header at '+o.at);\n }\n const start=r.p;\n const frame=r.object('ICE feature node');\n if(frame?.class!=='@node'||!frame.id||frame.id===0xffffffff)\n   throw Error('ICE does not have the checked feature node at '+start);\n o.node=frame;\n const p=r.p;\n r.edgeEnds.push(['iceNodeRead',r.currDigest.slice(0,8),r.saveCode,o.at,start,frame.at,p,\n  frame.id,frame.created?.version??null,frame.children?.map(x=>[x?.class??null,x?.ref??null])??null,\n  r.lastTypedProfile,r.next]);\n throw Error('end of checked ICE feature node at '+p);\n};\n";
const nl=String.fromCharCode(10);
const close="  r.lastTypedProfile=[o.index,o.id,o.at,r.p];"+nl+"  return;";
const extra="source=source.replace('const contourDocument=READ.moExtObject_c;',"+JSON.stringify(reader)+"+'const contourDocument=READ.moExtObject_c;');"+nl+
"source=source.replace("+JSON.stringify("  throw Error('end of checked profile naming list at '+r.p);")+","+JSON.stringify(close)+");"+nl;
source=source.replace(after,after+nl+extra);
vm.compileFunction(source,['require'])(createRequire(path));
