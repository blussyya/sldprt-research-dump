'use strict';
// Keep the EXP-657 node values and take the checked EXP-448 fork snapshots.
const assert=require('node:assert/strict');
function delta(b,prev,xt,replay) {
  const i=new xt.Reader(b,true), seen=new Map(), rec={}, stages=[],spans=[];
  const rows={covered:0,rec,stages,totals:{}};
  if (process.env.DETAIL) rows.spans=spans;
  const peek=()=>b.readUInt16BE(i.p);
  const note=(at,k,j)=>{
    assert.equal(at,rows.covered);
    rows.covered=i.p;
    const key=typeof k==='number'?'node':k;
    rows.totals[key]=(rows.totals[key]||0)+i.p-at;
    if (process.env.DETAIL) spans.push([at,i.p,k,j]);
  };
  const ptr=()=>i.ptr(), num=()=>i.num('n'), u=()=>i.num('d');
  function declaration(t) {
    const start=i.p, n=i.num('u'), base=xt.bases[t], fields=[];
    let name=xt.names[t];
    if (n===255) {
      assert(base,'no base '+t);
      fields.push(...base);
    } else if (!base) {
      name=i.shortstr();i.shortstr();
      for (let j=0;j<n;j++) fields.push(i.field());
    } else {
      let j=0;
      for (let op=i.chr();op!=='Z';op=i.chr()) {
        if (op==='I'||op==='A') fields.push(i.field());
        else {
          assert(op==='D'||op==='C');
          if (op==='C') fields.push(base[j]);
          j++;
        }
      }
      assert.equal(j,base.length);
      assert.equal(fields.length,n);
    }
    const original=prev.parsed.edits.find(x=>x.type===t);
    if (original) assert(prev.bytes.subarray(original.start,original.end).equals(b.subarray(start,i.p)));
    else (rows.extraTypes??=[]).push(t);
    seen.set(t,{fields,name});
  }
  function node() {
    const at=i.p,t=num();
    if (!seen.has(t)) declaration(t);
    const e=seen.get(t);
    const len=e.fields.some(x=>x.count==='*')?u():null,index=ptr();
    assert(len===null || (len>=0 && len<=1000000));
    const refs=[], fields=[],values={},pointerTags={};
    const mark=i.p;
    for (const x of e.fields) {
      const beg=i.p;
      const count=x.count==='*'?len:x.count, array=x.count==='*'||x.count!==1;
      let value;
      if(x.count==='*'&&x.transmit===false)value=null;
      else if(x.kind==='c'&&x.count==='*')value=i.str(count);
      else {
        const stored=[];
        for(let k=0;k<count;k++){
          if(x.kind==='h'){
            rows.wide=(rows.wide||0)+1;
            stored.push(Array.from({length:11},()=>i.num('f')));
          }else if(x.kind==='p'){
            const ref=ptr(), tag=i.byte();
            if(ref)refs.push([ref,tag,x.name]);
            assert(tag<2,'pointer tag');stored.push(ref);
            (pointerTags[x.name]??=[]).push(tag);
          }else stored.push(i.value(x.kind));
        }
        value=array?stored:stored[0];
      }
      values[x.name]=value;
      if (process.env.DETAIL) fields.push([beg,i.p,x.name,x.kind]);
    }
    rec[t]=(rec[t]||0)+1;
    note(at,t,index);
    if (process.env.DETAIL) spans.at(-1).push(mark,fields);
    return {index,type:t,name:e.name,length:len,refs,values,pointerTags,start:at,end:i.p,
      pointers:refs.map(([target,tag,field])=>({target,field,tag}))};
  }
  function nodes() {
    const all=[];
    while (peek()!==1) all.push(node());
    const pos=i.p;
    assert.equal(num(),1);
    assert.equal(num(),1);
    note(pos,'stop');
    return all;
  }
  try {
    i.header();
    note(0,'header');
    const at=i.p;
    assert.equal(num(),3);
    assert.equal(i.byte(),255);
    rows.root=ptr();rows.first=ptr();rows.word=u();
    note(at,'root');
    const changes=new Map();
    while (i.p<b.length) {
      const p=i.p;
      if (i.p+4===b.length && peek()===1) {
        assert.equal(u(),65537);
        note(p,'end');
        break;
      }
      assert.equal(num(),4);
      if (!stages.length) assert.equal(i.byte(),255);
      const id=ptr(),to=ptr(),prev=ptr();
      const extra=[ptr(),ptr()],header=[u(),u(),u(),u(),i.byte(),u()];
      note(p,'stage',id);
      const x={p,id,to,prev,extra,header};
      stages.push(x);
      // 0004 can encode removal index 3 too. Only a null link ends the chain.
      if (!to) {
        assert.deepEqual(header,[0,0,0,0,0,1]);
        continue;
      }
      const ins=nodes(), del=[];
      const start=i.p;
      x.removalOffset=start;
      x.startsWithFour=peek()===4;
      while (peek()!==1) del.push({index:ptr(),type:num()});
      num();x.word=u();
      note(start,'removed',id);
      const repl=nodes();
      x.ins=ins.length;x.del=del.length;x.repl=repl.length;
      changes.set(id,{ins,del,repl});
    }
    const by=new Map(stages.map(s=>[s.id,s]));
    assert.equal(by.size,stages.length);
    const live=new Map(prev.parsed.nodes.map(x=>[x.index,x])), visited=new Set();
    const mismatch={}, tags={};
    function miss(key) {mismatch[key]=(mismatch[key]||0)+1;}
    function apply(next,stage) {
      const {ins,del,repl}=changes.get(stage.id);
      const added=new Set(ins.map(v=>v.index)), changed=new Set(repl.map(v=>v.index));
      assert.equal(added.size,ins.length);
      assert.equal(changed.size,repl.length);
      for (const v of ins) {
        if (next.has(v.index)) miss('insert');
        next.set(v.index,v);
      }
      for (const v of del) {
        if (next.get(v.index)?.type!==v.type) miss('delete');
        next.delete(v.index);
      }
      for (const v of repl) {
        if (next.get(v.index)?.type!==v.type) miss('replace');
        next.set(v.index,v);
      }
      for (const v of [...ins,...repl]) for (const [ref,tag] of v.refs) {
        const k=(added.has(ref)?'new':changed.has(ref)?'rewrite':'old')+tag;
        tags[k]=(tags[k]||0)+1;
      }
      let remaining=0;
      for (const v of next.values()) {
        if (v.refs) {
          for (const [ref,tag] of v.refs) if (!next.has(ref)) remaining++;
        } else {
          for (const {target} of v.pointers) if (!next.has(target)) remaining++;
        }
      }
      if (remaining) miss('missing');
      stage.live=next.size;
      if(replay)replay(stage,next);
    }
    function followFork(origin, source, depth) {
      if (!origin.extra[0]) return;
      rows.maxForkDepth=Math.max(depth,rows.maxForkDepth||0);
      const side=new Map(source);
      let parent=origin.to;
      for(let j=origin.extra[0];j;j=by.get(j).prev) {
        const branch=by.get(j);
        assert(branch&&!visited.has(j));
        assert.equal(branch.to,parent);
        assert.equal(branch.header[4],1);
        if(parent===origin.to)assert.equal(branch.extra[1],origin.id);
        visited.add(j);
        // Nested alternatives start before the parent branch changes this state.
        const before=new Map(side);
        apply(side,branch);
        followFork(branch,process.env.FORK_POST?side:before,depth+1);
        parent=j;
      }
    }
    let last=0;
    for (let id=rows.first;id;id=by.get(id).to) {
      const stage=by.get(id);
      assert(stage && !visited.has(id));
      assert.equal(last,stage.prev);
      assert.equal(stage.header[4],0);
      visited.add(id);
      last=id;
      if (!stage.to) break;
      if (stage.extra[0]) {
        const trial=changes.get(stage.extra[0]);
        const conflicts=trial.ins.filter(n=>live.has(n.index)).length +
          [...trial.del,...trial.repl].filter(n=>live.get(n.index)?.type!==n.type).length;
        stage.earlyConflicts=conflicts;
      }
      apply(live,stage);
      followFork(stage,live,1);
    }
    assert.equal(rows.totals.end,4);
    rows.visited=visited.size;
    rows.mismatch=mismatch;
    rows.tags=tags;
    assert.equal(visited.size,stages.length);
    assert.equal(rows.covered,b.length);
  } catch(e) {rows.error=e.message.split('\n')[0]+' at '+i.p;}
  return rows;
}
module.exports={delta};
