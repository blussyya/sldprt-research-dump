'use strict';

const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const [reader,root]=process.argv.slice(2).map(n=>p.resolve(n));
const P=require(reader+'/src/parasolid/partition'),O=require(reader+'/src/container/ole');
const expected='118a3cb020176df010d601ce87296bcb383ce4a672756d0b0c70b0a7a6f5c56d';
let found=false;
for(const f of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(f))continue;
 const raw=fs.readFileSync(p.join(root,f));
 if(createHash('sha256').update(raw).digest('hex')!==expected)continue;
 const A=P.streams(raw),b=Buffer.from(A['Contents/OleItems']),magic=Buffer.from('d0cf11e0a1b11ae1','hex');
 const a=b.indexOf(magic);
 if(a!==41||b.indexOf(magic,a+magic.length)!==-1)throw Error('Unexpected compound file marker');
 const document=O.read(b.subarray(a)),entry=document.entries.filter(r=>r.name==='Package'&&r.type===2);
 if(entry.length!==1||entry[0].size!==17774)throw Error('Unexpected design table');
 process.stdout.write(Buffer.from(document.stream(entry[0])));
 found=true;
 break;
}
if(!found)throw Error('Missing control fixture');
