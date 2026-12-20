"""Audit alternate direct owners using the already verified LocalBodies reader."""
from pathlib import Path
import sys

s=Path(sys.argv[1]).read_text()
a="const checked=[...spans.values()].sort((a,b)=>a[0]-b[0]),edits=[],excluded={};"
new=r'''
 const alias=[];
 for(const e of g.nodes.filter(x=>x.type===EDGE)){
  const body=sets.get(e.index);
  if(!body)continue;
  const result=typedCurve(e,body,e,[]);
  if(result.why!=='otherSameBodyOwner')continue;
  const c=node(e.values.curve),owner=node(c.values.owner);
  let reason=null;
  const member=(id)=>{
    const x=node(id,EDGE);
    return x&&sets.get(x.index)?.index===body.index&&x.values.curve===c.index?x:null;
  };
  const chain=[], seen=new Set();
  if(owner.type!==EDGE)reason='ownerNotEdge';
  else if(!member(owner.index))reason='ownerCurveMismatch';
  else{
    let x=owner;
    for(;;){
      if(seen.has(x.index)){reason='badCircularReturn';break;}
      seen.add(x.index);chain.push(x);
      const backward=member(x.values.previous_on_curve),forward=member(x.values.next_on_curve);
      if(!backward||!forward||backward.values.next_on_curve!==x.index||forward.values.previous_on_curve!==x.index){
        reason='nonreciprocalOrUnscopedMember';break;
      }
      if(forward.index===owner.index)break;
      x=forward;
    }
  }
  if(!reason&&!seen.has(e.index))reason='candidateNotOnRing';
  if(!reason){
    const refs=(carrierUsers.get(c.index)??[]).filter(x=>x.type===EDGE);
    if(refs.length!==chain.length||!refs.every(x=>seen.has(x.index)))reason='otherStoredEdgeRef';
  }
  const fields0=[[c,'owner'],[e,'curve'],[e,'owner']];
  const witness=()=>[...fields0,...chain.flatMap(x=>[[x,'owner'],[x,'curve'],[x,'previous_on_curve'],[x,'next_on_curve']])];
  for(const [n,f] of fields0)slot(n,f);
  const controls0=[];
  const rawWitness=!reason?witness().map(([n,f])=>slot(n,f)):[];
  if(!reason){
    for(const d0 of [-4,-2,2,4]){
      controls0.push(rawWitness.every(s=>{
        const w=ptr(s.start+d0);
        return w?.[0]===s.value&&s.start+w[1]===s.end;
      }));
    }
  }
  alias.push({id:e.index,at:slot(e,'curve').start,width:slot(e,'curve').end-slot(e,'curve').start,body:body.index,
   curve:c.index,kind:c.name,seed:owner.index,seedType:owner.type,ringSize:chain.length,reason,tests:controls0,rawWitnessSlots:rawWitness.length,
   observedEdge:[e.values.previous_on_curve,e.values.next_on_curve],
   observedSeed:owner.type===EDGE?[owner.values.curve,owner.values.previous_on_curve,owner.values.next_on_curve]:[],
   chain:chain.map(x=>[x.index,x.values.previous_on_curve,x.values.next_on_curve])});
 }
 '''
assert a in s
s=s.replace(a,new+a).replace('assignmentDigest,notes,excluded,refused};','assignmentDigest,notes,excluded,refused,alias};')
sys.stdout.write(s)
