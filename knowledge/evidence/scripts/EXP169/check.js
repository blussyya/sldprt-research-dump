'use strict';

// EXP-169. Damage copies in memory. Keep the source bytes intact.
const {readFileSync}=require('node:fs');
const path=require('node:path'), assert=require('node:assert/strict');
const [root,reader]=process.argv.slice(2).map(s=>path.resolve(s));
const xt=require(path.join(reader,'src/parasolid/xt'));
const {streams,sections}=require(path.join(reader,'src/parasolid/partition'));
const {delta}=require('./stages');
const input=readFileSync(path.join(root,'test files new/SW2022/C00_cube_10mm/model.SLDPRT'));
const [a,d]=sections(streams(input)['Contents/Config-0-Partition'],0).out;
const base={bytes:Buffer.from(a.body),parsed:xt.parse(a.body,true)};
const source=Buffer.from(d.body);
const read=b=>delta(b,base,xt);
const ok=read(source);
assert(!ok.error);
assert.equal(ok.visited,3);
assert.equal(ok.covered,source.length);
assert.deepEqual(ok.mismatch,{});
const tests={};
function damaged(name,b) {
  const result=read(b);
  assert(result.error||Object.keys(result.mismatch||{}).length,name);
  tests[name]='rejected';
}
function change(name,p,v) {
  const b=Buffer.from(source);
  b[p]^=v;
  damaged(name,b);
}
change('rootType',100,1);
change('firstLink',105,1);
change('sideFlag',ok.stages[0].p+29,1);
change('endWord',source.length-1,1);
damaged('short',source.subarray(0,-1));
damaged('long',Buffer.concat([source,Buffer.alloc(1)]));
console.log(JSON.stringify(tests));
