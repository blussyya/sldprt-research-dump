'use strict';
const fs=require('node:fs');
const {createRequire}=require('node:module');
const {createHash}=require('node:crypto');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const path=require.resolve('../EXP288/dimension_handle_pointers');
const settings=require('./tail_edits.json');
let source=fs.readFileSync(path,'utf8');
assert.equal(createHash('sha256').update(source).digest('hex'),settings.replaySHA256);

function replace(from,to){
  assert.equal(source.split(from).length,2);
  source=source.replace(from,to);
}

replace('settings.edits)', 'settings.edits.concat(extraEdits))');
replace('const counts={}, seen=new Set();','const counts={}, seen=new Set(), display=[], footer=[];');
replace('r.currDigest=d;','r.currDigest=d;r.ddEvidence=display;r.footerEvidence=footer;');
replace('dimEvidence:Object.fromEntries(dims)','display,footer');

process.env.TRYA='1';
process.env.TRYB=process.env.NEW??'1';
process.env.TRYC=process.env.NEW??'1';
vm.compileFunction(source,['require','extraEdits'])(createRequire(path),settings.edits);
