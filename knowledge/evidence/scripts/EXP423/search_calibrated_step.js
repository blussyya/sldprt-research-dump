'use strict';

// EXP-423. Look for the calibrated curve steps outside display parameter arrays.
const fs=require('fs'),path=require('path'),crypto=require('crypto'),zlib=require('zlib');
const [root,maps,reader,ref,arrays,out]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(path.join(reader,'src/parasolid/partition'));
const S=JSON.parse(zlib.gunzipSync(fs.readFileSync(ref))).filter(r=>r.at(-1).results);
const W=new Map();
for(const [d,i,j,off,face,kind,n,R] of S){
 if(!R.adjustedStep)continue;
 if(!W.has(d))W.set(d,[]);
 W.get(d).push(R.adjustedStep);
}
const witnesses=new Map();
for(const [d,i,j,c,p,n,fields] of JSON.parse(zlib.gunzipSync(fs.readFileSync(arrays)))){
 if(!W.has(d)||!fields[8].length)continue;
 const k=[d,i,j].join(':');
 if(!witnesses.has(k))witnesses.set(k,[]);
 for(const [index,[a,b]] of fields[8].entries())witnesses.get(k).push([a+16,b,index]);
}
const outRows=[];
for(const src of ['test files online','test files original','test files new'])
for(const rel of fs.readdirSync(path.join(root,src),{recursive:true})){
 if(!/\.sldprt$/i.test(rel))continue;
 const raw=fs.readFileSync(path.join(root,src,rel)),d=crypto.createHash('sha256').update(raw).digest('hex'),t=W.get(d);
 if(!t)continue;
 const all=P.streams(raw), map=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,d+'.json.gz'))));
 const hits=[],counts={};
 function scan(b,kind,streamId,section,mode){
  const key=kind+':'+mode;
  counts[key]=(counts[key]??0)+b.length;
  for(const [n,f] of [[4,'readFloatLE'],[8,'readDoubleLE'],[4,'readFloatBE'],[8,'readDoubleBE']])
  for(let i=0;i+n<=b.length;i++){
   const v=b[f](i);
   if(!Number.isFinite(v))continue;
   for(let j=0;j<t.length;j++){
    const val=t[j],inv=1/val;
    if(Math.abs(v-val)<=val*1e-6)hits.push([kind,streamId,section,mode,i,f,'step',j]);
    if(Math.abs(v-inv)<=inv*1e-6)hits.push([kind,streamId,section,mode,i,f,'reciprocal',j]);
   }
  }
 }
 for(const s of map.streams){
  const b=Buffer.from(all[s.name]??[]);
  if(b.length!==s.n)continue;
  scan(b,s.type,s.id,null,'raw');
  for(const [i,p] of s.parts.entries()){
    const data=[];
    if(!p.chunks||!p.chunks.length)continue;
    let ok=true;
    for(const [a,b0] of p.chunks){
     try{data.push(zlib.inflateSync(b.subarray(a+8,b0)));}catch{ok=false;break;}
    }
    if(ok)scan(Buffer.concat(data),s.type,s.id,i,'expanded');
  }
 }
 const annotated=hits.map(r=>{
  const [kind,i,j,mode,a,f,measure,index]=r;
  const spans=mode!=='expanded'?[]:(witnesses.get([d,i,j].join(':'))??[]);
  const arrays=spans.filter(([x,y])=>x<=a&&a+(f.includes('Double')?8:4)<=y).map(x=>x[2]);
  return [...r,arrays];
 });
 outRows.push([d,Object.values(counts).reduce((a,b)=>a+b,0),annotated]);
}
outRows.sort((a,b)=>a[0].localeCompare(b[0]));
const raw=Buffer.from(JSON.stringify(outRows));
fs.writeFileSync(out,zlib.gzipSync(raw));
console.log(JSON.stringify({files:outRows.map(([d,bytes,hits])=>({sha256:d,bytes,matches:hits.length,
 outsideParameterArrays:hits.filter(x=>!x.at(-1).length).length,
 secondParameterArray:hits.filter(x=>x.at(-1).includes(1)).length})),
 rangesSHA256:crypto.createHash('sha256').update(raw).digest('hex')},null,2));
