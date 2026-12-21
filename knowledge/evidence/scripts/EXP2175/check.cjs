'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,Q,I,ORI,NET]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern');
const selected=JSON.parse(fs.readFileSync(Q)).rows;
const inv=JSON.parse(fs.readFileSync(I));
const certified=new Set(['solids','sheets','additionalSourceCases'].flatMap(k=>inv[k].map(r=>r.fileSHA256)));
const want=new Map(selected.map(p=>[p.h,p]));
const covered=[];let found=0;const noDirectory=[];
for(const [group,base] of [['original',ORI],['net',NET]]){
 for(const filename of fs.readdirSync(base,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(filename)||filename.split(path.sep).some(k=>k==='.git'||k==='not-a-part'))continue;
    const raw=fs.readFileSync(path.join(base,filename)),h=createHash('sha256').update(raw).digest('hex');
    const record=want.get(h);if(!record||record.group!==group)continue;
    want.delete(h);found++;
    const ole=M.isOLE2(raw);
    const e=ole?O.read(raw).entries.filter(r=>r.type===2):M.readDirectory(raw);
    if(!e){noDirectory.push(h);continue;}
    if(e.some(x=>String(x.name).toLowerCase().includes('displaylist')))continue;
    const c=record.explicit,sel=record.sel;
    covered.push({h,group,code:Number(record.code),config:sel.selected,oldSelection:sel.why,
                  nativeFaceCount:c.faces,nativeBodyCount:c.bodies,nativeEdgeCount:c.edges,nativeVertexCount:c.vertices,
                  primaryFaces:record.primaryFaces,localKeptFaces:record.localKeptFaces,
                  admittedInventory:certified.has(h),ole});
 }
}
assert.equal(want.size,0);
console.log(JSON.stringify({found,noDirectory,rows:covered.sort((a,b)=>a.h.localeCompare(b.h))}));
