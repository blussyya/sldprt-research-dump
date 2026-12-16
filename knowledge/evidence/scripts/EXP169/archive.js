'use strict';

const assert=require('node:assert/strict');
const {Reader}=require('../EXP079/archive');
const {parse}=require('../EXP088/history/biography');

function archive(b,name,frames,book) {
  const r=new Reader(b,1);
  function take(k,fn) {
    const p=r.p;
    const result=fn();
    book.push([p,r.p,k]);
    return result;
  }
  function header(label) {
    const tag=r.u16();
    if (tag===65535) {
      r.u16();
      assert.equal(r.bytes(r.u16()).toString('ascii'),label);
    } else assert(tag&0x8000);
  }
  if (name==='History') {
    take('historyClass',()=>header('moVersionHistory_c'));
    const count=take('historyCount',()=>r.u32());
    for (let j=0;j<count;j++) {
      take('save',()=>{r.u32();r.u16();r.u32();r.str();r.u32();});
      take('dateCodes',()=>{header('moDateCodeHistory_c');r.bytes(4*r.u32());});
    }
    if (r.p<b.length) take('historyTail',()=>{
      assert.equal(r.u32(),0);
      r.bytes(18);
    });
  } else if (name==='Biography') {
    // EXP-088: keep the two snapshot ranges and omit local path values.
    const {records}=parse(b);
    book.push([0,records[0]?.offset||b.length,'bioHeader']);
    for (const x of records) {
      const [a,z]=x.snapshots.map(s=>s.offset);
      book.push([x.offset,a,'bioRecord'],[a,z,'snapshot'],[z,x.end,'snapshot']);
    }
    return;
  } else if (name==='LocalBodies') {
    const count=take('localCount',()=>r.u32());
    let j=0;
    for (let k=0;k<count;k++) {
      take('localName',()=>r.str());
      const len=frames[j].start-r.p;
      assert([10,18].includes(len));
      let n=1;
      if (len===18) {
        take('localSections',()=>{assert.equal(r.u32(),0);n=r.u32();});
      }
      for (let l=0;l<n;l++) {
        const x=frames[j++];
        take('localHeader',()=>{
          r.u32();
          assert.equal(r.u8(),0);
          assert.equal(r.u32(),x.end-x.start+1);
          assert.equal(r.u8(),0);
        });
        assert.equal(r.p,x.start);
        r.p=x.end;
      }
    }
    assert.equal(j,frames.length);
  } else return;
  assert.equal(r.p,b.length);
}
module.exports={archive};
