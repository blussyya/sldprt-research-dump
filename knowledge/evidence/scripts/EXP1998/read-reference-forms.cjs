'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto'),{createInterface}=require('node:readline');
const [s,proof]=process.argv.slice(2).map(x=>path.resolve(x));
const {Reader}=require(s+'/EXP079/archive');
const rows=new Map();
for(const r of JSON.parse(fs.readFileSync(proof,'utf8')).rows){
  const k=r[0]+':'+r[1];
  rows.set(k,[...(rows.get(k)??[]),r]);
}
const d=b=>createHash('sha256').update(b).digest('hex');
let lists=0,short=0,long=0;
(async()=>{
for await(const line of createInterface({input:process.stdin})){
  const [h,code,ss]=JSON.parse(line);
  for(const [i,name,raw] of ss){
    const key=h+':'+i, want=rows.get(key);
    if(!want)continue;
    rows.delete(key);
    assert(name.endsWith('-ResolvedFeatures'));
    const b=Buffer.from(raw,'base64');
    for(const [,,c,a,z,n,end,footer,s0,l0,rawHash] of want){
      assert(c===code&&a-2<end&&end<z&&d(b.subarray(a-2,end))===rawHash);
      const r=new Reader(b,1,{});
      r.p=a-2;
      const start=r.p,next=r.next;
      assert.equal(r.object('checked first null'),null);
      let last=0,S=0,L=0;
      for(let j=1;j<n;j++){
        const before=r.p,result=r.object('checked reference form');
        assert(result&&Object.hasOwn(result,'ref')&&result.ref>last);
        last=result.ref;
        if(r.p-before===2)S++;
        else {assert.equal(r.p-before,6);L++;}
      }
      assert.equal(r.p,end);assert.equal(r.next,next);
      assert.equal(r.classes.size,0);assert.equal(r.objects.size,0);
      assert.equal(S,s0);assert.equal(L,l0);
      lists++;short+=S;long+=L;
    }
  }
}
assert.equal(rows.size,0);
console.log(JSON.stringify({lists,short,long}));
})().catch(e=>{console.error(e);process.exitCode=1;});
