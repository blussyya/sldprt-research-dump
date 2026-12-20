'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const [R,F]=process.argv.slice(2).map(x=>path.resolve(x));
const raw=fs.readFileSync(F), file=createHash('sha256').update(raw).digest('hex');
assert.equal(file,'dd95c2a7b9e22992303919006f1b4f328e9635826ed10754a55909b401b62669');
const ole=require(R+'/src/container/ole').read(raw);
const scopes=['Config-0','Config-0-LWDATA','KeyWords__ZLB','CMgr','CMgrHdr2','ModelStamps'];
const data={};
for(const s of scopes){
    const rows=ole.entries.filter(x=>x.type===2&&x.name===s);
    assert.equal(rows.length,1);
    data[s]=Buffer.from(ole.stream(rows[0])).toString('base64');
}
process.stdout.write(JSON.stringify({file,data})+'\n');
