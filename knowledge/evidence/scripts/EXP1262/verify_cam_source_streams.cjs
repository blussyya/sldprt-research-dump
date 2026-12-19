'use strict';

const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const [root,reader,digests]=process.argv.slice(2).map(x=>path.resolve(x));
const {streams}=require(reader+'/src/parasolid/partition');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const expected=new Map(JSON.parse(fs.readFileSync(digests)).map(q=>[q[0],q]));
const rows=[];
for (const name of fs.readdirSync(root,{recursive:true}).sort()) {
 if (!/\.sldprt$/i.test(name)) continue;
 const raw=fs.readFileSync(path.join(root,name));
 const hash=digest(raw);
 const row=expected.get(hash);
 if (!row) continue;
 expected.delete(hash);
 const parts=streams(raw);
 const fixed=(s)=>Object.keys(parts).filter(t=>t.split('/').at(-1)===s);
 const k=fixed('GSSLMachineWorks'), j=fixed('CMgrHdr2');
 const cam=k.length===1 && digest(parts[k[0]])===row[2];
 const header=row[3]===null?!j.length:j.length===1 && digest(parts[j[0]])===row[3];
 rows.push([hash,row[1],cam,header]);
}
if (expected.size) throw Error('Expected source files missing: '+expected.size);
rows.sort((a,b)=>a[0].localeCompare(b[0]));
console.log(JSON.stringify({streams:rows.length,camBytesMatch:rows.filter(x=>x[2]).length,
                            cadHeaderBytesMatch:rows.filter(x=>x[3]).length,rows}));
