'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');
const [R,ROOT,WJSON,MODE]=process.argv.slice(2);
const Z=require(R+'/src/container/modern'),H=require(R+'/src/container/history');
const want=new Set(JSON.parse(WJSON)),seen=new Set(),C={},groups={},rows=[];
const transformCounts={};
const inc=(k,n=1)=>C[k]=(C[k]||0)+n;
const count=(m,k,n=1)=>m[k]=(m[k]||0)+n;
function dos(t){const y=t.getUTCFullYear(),mo=t.getUTCMonth()+1,d=t.getUTCDate(),hh=t.getUTCHours(),mi=t.getUTCMinutes(),sec=t.getUTCSeconds();if(y<1980||y>2107)return null;return ((((y-1980)<<9|mo<<5|d)<<16)|(hh<<11|mi<<5|(sec>>1)))>>>0;}
function validDos(v){const y=1980+(v>>>25),mo=(v>>>21)&15,d=(v>>>16)&31,hh=(v>>>11)&31,mi=(v>>>5)&63,sec=(v&31)*2;return mo>=1&&mo<=12&&d>=1&&d<=new Date(Date.UTC(y,mo,0)).getUTCDate()&&hh<24&&mi<60&&sec<60;}
function logSeconds(bytes,code){
 let at=0;
 function need(n){assert(Number.isInteger(n)&&n>=0&&at+n<=bytes.length);}
 function u8(){need(1);return bytes[at++];}
 function u16(){need(2);let v=bytes.readUInt16LE(at);at+=2;return v;}
 function u32(){need(4);let v=bytes.readUInt32LE(at);at+=4;return v;}
 function cls(name,schema=1){assert.equal(u16(),65535);assert.equal(u16(),schema);let n=u16();need(n);assert.equal(bytes.subarray(at,at+n).toString('ascii'),name);at+=n;}
 function tag(x){assert.equal(u16(),0x8000+x);}
 function count(){let n=u16();if(n===65535)n=u32();assert(n<=bytes.length);return n;}
 function str(read=false){
  let n=u8(),wide=false;
  if(n===255){n=u16();if(n===0xfffe){wide=true;n=u8();if(n===255)n=u16();}if(n===65535)n=u32();}
  let size=n*(wide?2:1);need(size);let s=read?bytes.subarray(at,at+size).toString(wide?'utf16le':'latin1'):null;at+=size;return s;
 }
 cls('moHeader_c');
 if(code>=15000)assert.equal(u32(),1);
 cls('su_CStringArray',0);for(let i=count();i;i--)str();
 tag(3);for(let i=count();i;i--)str();
 cls('suObList');let logs=count();assert(logs>0);const out=[];
 for(let j=0;j<logs;j++){
  if(j===0)cls('moLogs_c');else tag(8);
  let n=count();
  for(let k=0;k<n;k++){
   if(j===0&&k===0)cls('moStamp_c');else tag(10);
   const ev=u16();u16();u16();const sec=u32(),txt=str(true);
   assert.equal(({Created:0,Modified:1,Deleted:2})[txt],ev);assert(sec>=315532800&&sec<2082758400);
   out.push(sec);
  }
  u32();str();
 }
 return {seconds:out,end:at,logs};
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const b=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(b).digest('hex');
 if((MODE==='original'?!want.has(h):want.has(h))||seen.has(h))continue;seen.add(h);
 if(Z.isOLE2(b)){inc('ole');continue;}
 inc('modern');
 const es=Z.readDirectory(b);if(!es){inc('directoryRefused');continue;}
 const u16=a=>b.readUInt16LE(a),u32=a=>b.readUInt32LE(a);
 let valid=[];
 for(let at=b.length-22;at>=Math.max(8,b.length-65536);at--){
  if(u32(at+4)!==0||u16(at+8)!==es.length||u16(at+10)!==es.length||u16(at+20)!==0||8+u32(at+12)+u32(at+16)!==at)continue;
  let q=8+u32(at+16),cs=null,ok=true,records=[];
  for(const e of es){
   if(q+46>at){ok=false;break;}
   let n=u16(q+28),end=q+46+n+u16(q+30)+u16(q+32),a=e.header;
   if(end>at||a+30+n>b.length||8+u32(q+42)!==a||u16(a+26)!==n||u32(q+16)!==e.crc||u32(q+20)!==e.compSize||u32(q+24)!==e.size||!b.subarray(q+46,q+46+n).equals(b.subarray(a+30,a+30+n))||cs!==null&&u32(q)!==cs){ok=false;break;}
   cs=u32(q);records.push([a,q,a+10,q+12]);q=end;
  }
  if(ok)valid.push([at,records]);
 }
 if(valid.length!==1){inc('independentDirectoryRefused');continue;}
 const [end,recs]=valid[0];inc('independentDirectory');
 const history=H.saved(es.map(x=>x.name),n=>{
  assert(/(?:^|\/)History$/.test(n));const e=es.find(x=>x.name===n);
  const d=inflateRawSync(b.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
  assert.equal(d.length,e.size);assert.equal(Z.crc32(d),e.crc);return d;
 });
 const events=history.history.filter(x=>x.time),seconds=new Set(events.map(x=>Math.floor(new Date(x.time).getTime()/1000)));
 const dosUTC=new Set(events.map(x=>dos(new Date(x.time))).filter(x=>x!==null)),build=new Set(history.history.filter(x=>x.date).map(x=>x.date.year*1000+x.date.day)),release=new Set(history.history.map(x=>x.version));
 if(seconds.size)inc('filesWithHistoryTime');
 if(history.error)inc('historyRefused');
 let logTimes=new Set(),logDos=new Set(),logStatus='absent';
 const header=es.find(x=>/^(?:Contents\/)?Header2$/i.test(x.name));
 if(header){
  inc('headerStreams');
  const d=inflateRawSync(b.subarray(header.dataStart,header.dataStart+header.compSize),{maxOutputLength:Math.max(1,header.size)});
  assert.equal(d.length,header.size);assert.equal(Z.crc32(d),header.crc);
  try {
   const l=logSeconds(d,history.version??history.history.at(-1)?.version);
   logTimes=new Set(l.seconds);logDos=new Set(l.seconds.map(t=>dos(new Date(t*1000))).filter(t=>t!==null));
   logStatus='parsed';inc('headerLogParsed');inc('headerLogRows',l.logs);inc('headerLogStamps',l.seconds.length);
  } catch(e){logStatus='refused';inc('headerLogRefused');}
 }
 const uniq=new Set(),stats={};
 for(let j=0;j<recs.length;j++){
  let [a,q,ls,cs]=recs[j],v=u32(ls),w=u32(cs),e=es[j];
  inc('entries');count(stats,'entries');uniq.add(v);
  if(v===w){inc('exactLocalCentral');count(stats,'copy');}
  if(v===0)inc('zero');
  if(validDos(v))inc('validDos');
  if(seconds.has(v)){inc('exactHistorySeconds');count(stats,'seconds');}
  if(dosUTC.has(v)){inc('exactHistoryDosUTC');count(stats,'dos');}
  if(build.has(v))inc('exactHistoryBuildDay');
  if(release.has(v))inc('exactHistoryRelease');
  if(v===e.crc)inc('equalCRC');
  if(v===e.compSize)inc('equalCompressedSize');
  if(v===e.size)inc('equalUncompressedSize');
  if(v===u32(0))inc('equalFileKeyWord');
  const transforms={
   identity:v,
   nibbleRotateEachByte:(((v&0xf0f0f0f0)>>>4)|((v&0x0f0f0f0f)<<4))>>>0,
   reverseByteOrder:(((v&255)<<24)|((v&0xff00)<<8)|((v>>>8)&0xff00)|(v>>>24))>>>0,
   swapHalfWords:((v<<16)|(v>>>16))>>>0,
   xorFileKey:(v^u32(0))>>>0
  };
  for(const [name,t] of Object.entries(transforms)){
   const m=transformCounts[name]||={tests:0};count(m,'tests');if(validDos(t))count(m,'validDos');
   if(seconds.has(t))count(m,'historySeconds');if(dosUTC.has(t))count(m,'historyDosUTC');if(build.has(t))count(m,'historyBuildDay');if(release.has(t))count(m,'historyRelease');if(logTimes.size){count(m,'headerLogTests');if(logTimes.has(t))count(m,'headerLogSeconds');if(logDos.has(t))count(m,'headerLogDosUTC');}
  }
  for(const d of [-4,-2,2,4])if(u32(ls+d)===w)inc('localShiftMatch'+d);
  for(const d of [-4,-2,2,4])if(u32(cs+d)===v)inc('centralShiftMatch'+d);
  // Keep only metadata offsets and exact-copy status, not raw names or stamp values.
 }
 count(groups,uniq.size);
 rows.push([h,history.version??history.history.at(-1)?.version??null,b.length,end,recs.length,uniq.size,stats,logStatus,createHash('sha256').update(JSON.stringify(recs)).digest('hex')]);
}
assert.equal(seen.size,MODE==='original'?217:1000);assert.equal(C.modern,MODE==='original'?178:661);assert.equal(C.independentDirectory,C.modern);assert.equal(C.exactLocalCentral,C.entries);
console.log(JSON.stringify({counts:C,distinctStampCountGroups:groups,transformCounts,rows:rows.sort((a,b)=>a[0].localeCompare(b[0]))}));
