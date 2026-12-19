'use strict';
const fs=require('node:fs');
const path=require('node:path');
const zlib=require('node:zlib');
const {createHash}=require('node:crypto');
const [reader,legacy,...files]=process.argv.slice(2);
const M=require(path.resolve(reader,'src/container/modern'));
const O=require(path.resolve(reader,'src/container/ole'));
const H=require(path.resolve(reader,'src/container/history'));
const {loadReader}=require(path.resolve(legacy,'native_sphere_core.cjs'));
const A=loadReader(reader);
const ROOT=Buffer.from('303da383c527ce11bfd400400513bb57','hex');
const OBSERVED={
 '4811427e':[68,34],'03b72028':[68,34],'55877f0d':[68,34],'2c9f6a79':[68,34],
 'c8d5882c':[68,34],'7339835a':[39,20],'54b94295':[68,34],'85cf774e':[68,34],
 'f4f467d3':[68,34],'9cf43f08':[129,65],
};

function metadata(raw){
 const ole=M.isOLE2(raw)?O.read(raw):null;
 const entries=ole?ole.entries:M.readDirectory(raw);
 if(!entries)throw Error('Unreadable directory');
 const ns=entries.map(e=>e.name);
 const read=n=>{
  const e=entries.find(v=>v.name===n);
  if(!e)throw Error('Missing metadata stream');
  if(ole)return Buffer.from(ole.stream(e));
  const bytes=zlib.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(e.size,1)});
  if(bytes.length!==e.size||M.crc32(bytes)!==e.crc)throw Error('Metadata integrity mismatch');
  return bytes;
 };
 const def=ns.find(x=>/^(?:Contents\/)?Definition$/.test(x));
 const b=read(def);
 const root=b.indexOf(ROOT);
 if(![16,20].includes(root)||b.indexOf(ROOT,root+16)>=0)throw Error('Definition identifier');
 const W=b.readUInt32LE(0);
 const history=H.saved(ns,read);
 if(history.error)throw Error(history.error);
 const writer=M.displayListsVersion(Object.fromEntries(ns.map(n=>[n,null])));
 return {definition:[0,4,8,12].map(j=>b.readUInt32LE(j)),identifierOffset:root,
   archiveKind:ole?'ole':'indexed',lastHistoryCode:history.history.at(-1)?.version??null,
   oleVersionStorage:ole?entries.filter(e=>e.type===1&&/^_(?:MO|DL)_VERSION_[0-9]+$/.test(e.name)).map(e=>e.name).sort():[],
   namespaceSaveCode:history.version,namespaceDisplayWriter:writer,denominator:W};
}

function comparison(f){
 const raw=fs.readFileSync(f),sha=createHash('sha256').update(raw).digest('hex'),h=sha.slice(0,8);
 const expected=OBSERVED[h];
 if(!expected)throw Error('Unknown test fixture');
 const {S}=A.sphere(raw),r=S.r,m=metadata(raw);
 const steps=t=>[2*Math.PI,Math.PI].map(x=>x/(4*Math.asin(Math.sqrt(t/(2*r)))));
 const trial=(diameter,add=0)=>{
  const tolerance=.025*diameter/m.denominator;
  const exact=steps(tolerance),counts=exact.map(s=>Math.ceil(s)+add);
  return {toleranceMetres:tolerance,continuousIntervals:exact,counts,
          matches:counts.every((n,i)=>n===expected[i])};
 };
 const interval=(s,n)=>2*r*Math.sin(s/(4*n))**2;
 const [u,v]=expected;
 const bounds=[Math.max(interval(2*Math.PI,u),interval(Math.PI,v)),
               Math.min(interval(2*Math.PI,u-1),interval(Math.PI,v-1))];
 return {sha,...m,radiusMetres:r,observed:expected,requiredToleranceMetres:bounds,
   byDiagonal:trial(Math.sqrt(12)*r),byMaximumExtent:trial(2*r),
   byMaximumExtentPlusOne:trial(2*r,1)};
}

const rows=files.map(comparison).sort((a,b)=>a.sha.localeCompare(b.sha));
if(new Set(rows.map(q=>q.sha)).size!==Object.keys(OBSERVED).length||rows.length!==Object.keys(OBSERVED).length)
 throw Error('Incomplete ten-file fixture set');
const totals={};
for(const k of ['byDiagonal','byMaximumExtent','byMaximumExtentPlusOne'])
 totals[k]=rows.filter(q=>q[k].matches).length;
console.log(JSON.stringify({totals,rows},null,2));
