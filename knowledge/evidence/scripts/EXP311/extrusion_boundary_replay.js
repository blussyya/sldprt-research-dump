'use strict';
const fs=require('node:fs');
const {createRequire}=require('node:module');
const {createHash}=require('node:crypto');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const path=require.resolve('../EXP291/display_distance_tails');
const settings=require('./extrusion_edits.json');
let source=fs.readFileSync(path,'utf8');
assert.equal(createHash('sha256').update(source).digest('hex'),settings.sha256);

function replace(a,b){
  assert.equal(source.split(a).length,2);
  source=source.replace(a,b);
}

replace('display=[], footer=[];', 'display=[], footer=[], chooser=[], from=[];');
replace('r.footerEvidence=footer;', 'r.footerEvidence=footer;r.chooserNotes=chooser;r.fromNotes=from;');
replace("'display,footer'", "'chooser,from'");
replace('(createRequire(path),settings.edits)', '(createRequire(path),settings.edits.concat(extraPatches))');

process.env.NEW='1';
process.env.CHOOSER=process.env.BOUNDARIES??'1';
process.env.FROMSPEC=process.env.BOUNDARIES??'1';
vm.compileFunction(source,['require','extraPatches'])(createRequire(path),settings.edits);
