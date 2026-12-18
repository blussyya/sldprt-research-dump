'use strict';
const fs=require('node:fs'),p=require('node:path'),{createRequire}=require('node:module');
const src=p.resolve(__dirname,'../EXP781/replay_preloaded_curve_contexts.cjs');
const text=fs.readFileSync(src,'utf8');
const old="if(!['c613782b','4803f393','d0d61cde'].includes(id))continue;";
const oldClass="['moFR_c','moExtObject_c','moCStringHandle_c','moUnitComponent_c','moNodeName_c'].includes(v.name)";
if(!text.includes(old)||!text.includes(oldClass))throw Error('source reader changed');
const code=text.replace(old,"if(id!=='4803f393')continue;").replace(oldClass,
  "[0x2d,0x40,0x42,0x49].includes(j)");
new Function('require','__dirname',code)(createRequire(src),p.dirname(src));
