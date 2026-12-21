'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,LIST,ORI,NET]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const hash=b=>createHash('sha256').update(b).digest('hex');
const rows=new Map(JSON.parse(fs.readFileSync(LIST)).rows.map(r=>[r.h,r]));
for(const [group,dir] of [['original',ORI],['net',NET]]){
    for(const f of fs.readdirSync(dir,{recursive:true}).sort()){
       if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
       const raw=fs.readFileSync(path.join(dir,f)),h=hash(raw),q=rows.get(h);
       if(!q||q.group!==group)continue;
       rows.delete(h);
       const a=L.archive(raw);assert.equal(a.code,q.code);
       const safe=k=>a.names.filter(n=>n.replace(/^Contents\//i,'').toLowerCase()===k.toLowerCase());
       function field(k){
          const ks=safe(k);
          if(ks.length!==1)return null;
          const b=a.read(ks[0]);return [hash(b),b.toString('base64')];
       }
       const structures={};
       for(const n of a.names){
          const m=/^(?:Contents\/)?Config-(\d+)-(Partition|FeatureBodies\/LocalBodies)$/i.exec(n);
          let i,k;
          if(m){i=Number(m[1]);k=m[2].toLowerCase()==='partition'?'ordinary':'local';}
          else if(/^(?:Contents\/)?Partition$/i.test(n)){i=0;k='ordinary';}
          else continue;
          structures[i]??={ordinary:0,local:0};structures[i][k]++;
       }
       process.stdout.write(JSON.stringify({h,group,code:q.code,head:field('CMgrHdr2'),manager:field('CMgr'),structures})+'\n');
    }
}
assert.equal(rows.size,0);
