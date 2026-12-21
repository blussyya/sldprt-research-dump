const leftovers=new Map(fs.readFileSync(process.env.RESIDUAL,'utf8').trim().split('\n').map(x=>JSON.parse(x))
  .map(([h,s,f,xs])=>[key(h,s,f),xs]));
function inspect(xt,g,t,proof){
  const N=new Map(g.nodes.map(q=>[q.index,q]));
  const I=new Map(g.spans.filter(s=>s.label==='node_index').map(s=>[s.value,s]));
  const V=new Map(g.spans.filter(s=>s.node!==undefined).map(s=>[s.node+':'+s.label,s]));
  const spans=new Map(g.spans.filter(s=>s.node!==undefined).map(s=>[s.start,s]));
  const want=leftovers.get(key(proof.h,proof.stream,proof.frame));assert(want);
  const labels=new Set(['ATTRIB_DEF.next','BODY.next','BODY.previous']);
  const marks=[],unresolved=[],counts={},shifted={wordChecks:0,wordSame:0};
  const info=(j)=>N.get(j);
  function p(at){
    if(at<0||at+2>xt.length)return null;
    const a=xt.readInt16BE(at);
    if(a>0)return [a-1,2];
    if(a===0||at+4>xt.length)return null;
    const b=xt.readInt16BE(at+2);
    return b>0?[b*32767-a-1,4]:null;
  }
  function head(n){
    const s=I.get(n.index);assert.equal(xt.readInt16BE(n.start),n.type);
    assert(s&&s.start>=n.start+2&&s.end<=n.end);
    assert.deepEqual(p(s.start),[n.index,s.end-s.start]);
    if(n.length!==null)assert.equal(xt.readInt32BE(s.start-4),n.length);
  }
  function slot(n,f){
    const q=V.get(n.index+':'+n.name+'.'+f);
    assert(q&&q.kind==='p'&&q.start>=n.start&&q.end<=n.end);
    assert.equal(n.values[f],q.value);
    assert.deepEqual(p(q.start),[q.value,q.end-q.start]);
    return q;
  }
  const tests=['ATTRIB_DEF','BODY'],allowedDef=new Set();
  for(const q of N.values())if(q.type===81){
    const a=info(slot(q,'definition').value);
    if(a?.type!==80)continue;
    const id=info(slot(a,'identifier').value);
    if(id?.type===79){head(q);head(a);head(id);allowedDef.add(a.index);}
  }
  for(const [a,z,k,t] of want){
    if(!labels.has(k))continue;
    assert.equal(t,'p');
    const s=spans.get(a);assert(s&&s.label===k&&s.end===z);
    const [owner,f]=k.split('.'),n=info(s.node);
    assert(n?.name===owner&&tests.includes(owner));
    head(n);assert.equal(slot(n,f),s);
    let shape=null;let witness=null;
    if(s.value===0){
      assert.equal(z-a,2);assert.equal(xt.readInt16BE(a),1);
      shape='literalNull';
    }else if(n.type===80){
      const m=info(s.value);
      if(m?.type===80&&m!==n){
        const id=info(slot(n,'identifier').value),mid=info(slot(m,'identifier').value);
        if(id?.type===79&&mid?.type===79){head(m);head(id);head(mid);shape='typedDefinitionSuccessor';witness=[m.index,allowedDef.has(n.index),allowedDef.has(m.index)];}
      }
    }else if(n.type===12){
      const m=info(s.value),reverse=f==='next'?'previous':'next';
      if(m?.type===12&&m!==n&&slot(m,reverse).value===n.index){head(m);shape='typedReciprocalBody';witness=[m.index];}
    }
    if(!shape){const m=info(s.value);const id=n.type===80?info(slot(n,'identifier').value):null;
      bump(counts,k+':'+(m?'wrongTypeOrReciprocity.'+m.type:'unresolved'),z-a);
      unresolved.push([k,n.index,s.value,m?.type??null,id?.type??null]);continue;}
    bump(counts,k+':'+shape,z-a);
    for(const shift of [-4,-2,2,4]){
      shifted.wordChecks++;
      const q=p(a+shift);if(q?.[0]===s.value&&q[1]===z-a)shifted.wordSame++;
    }
    marks.push([a,z,k,n.index,shape,witness]);
  }
  const heads=[];
 for(const n of N.values()){
  if(n.type===80){const id=info(slot(n,'identifier').value);if(id?.type!==79)continue;head(n);head(id);
   heads.push([n.index,n.type,slot(n,'next').value,sha(Buffer.from(id.values.string,'utf8'))]);}
  if(n.type===12){head(n);heads.push([n.index,n.type,slot(n,'next').value,slot(n,'previous').value]);}
 }
 return {counts,marks,shifted,unresolved,heads,world:g.nodes.filter(n=>n.type===101).length};
}
