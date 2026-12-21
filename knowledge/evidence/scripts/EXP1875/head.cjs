'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,FIX,MAN]=process.argv.slice(2).map(x=>path.resolve(x));
const X=require(R+'/src/parasolid/xt'),P=require(R+'/src/parasolid/partition'),B=require(R+'/src/brep/native');
const G=require(R+'/src/geom/eval');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const hash=b=>createHash('sha256').update(b).digest('hex');
const codec={inflate:input=>{
  const q=z.inflateSync(input,{info:true,maxOutputLength:128*1024*1024});
  assert.equal(q.engine.bytesWritten,input.length);return q.buffer;
},inflateRaw:z.inflateRawSync};
