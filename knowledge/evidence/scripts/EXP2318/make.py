from pathlib import Path
import sys
s=Path(sys.argv[1]);t=(s/'EXP1941/native.cjs').read_text()
a=t.index('function names');z=t.index('for(const rel')
print(t[:a]+'''
function names(nodes){
 const N=new Map(nodes.map(n=>[n.index,n])), out=[];
 for(const n of nodes){
  if(n.name!=='POINT')continue;
  const v=N.get(n.values.owner);
  if(v?.name==='VERTEX'&&v.values.point===n.index&&Array.isArray(n.values.pvec)&&n.values.pvec.length===3)
   out.push([n.index,v.index,n.values.pvec]);
 }
 return out;
}
'''+t[z:t.index('   const {a,z,owner')]+'''
   assert.equal(dg,r.streamSHA256);
   const fromEnd={7000:191,8000:191,9000:191,10000:191,11000:215,12000:223,13000:227};
   const p=r.end-fromEnd[r.c];
   assert(Number.isSafeInteger(p)&&r.x<p&&p+28<r.end);
   assert.equal(b.subarray(p,p+4).toString('hex'),'fffeff00');
   const Q=[-4,-2,0,2,4].map(s=>Array.from({length:3},(_,k)=>b.readDoubleLE(p+4+s+8*k)));
   function test(states){
    let count=Array(5).fill(0),near=0;
    const hits=[];
    for(const [j,t,n] of states){
     for(const [k,q] of Q.entries()){
      if(!q.every(Number.isFinite)||q.every(x=>x===0))continue;
      const hit=n.filter(row=>row[2].every((v,l)=>Object.is(q[l],v)));
      if(hit.length){count[k]++;if(k===2)hits.push([j,t,hit.map(h=>h.slice(0,2))]);}
     }
     if(Q[2].some(x=>x!==0)&&n.some(x=>Math.hypot(...x[2].map((v,l)=>v-Q[2][l]))<=1e-9))near++;
    }
    return {states:states.length,points:states.reduce((a,x)=>a+x[2].length,0),count,hits,near};
   }
   out.push({h,i,cfg,p,nonzero:Q[2].some(x=>x!==0),own:test(scope),siblings:siblings.map(x=>[Number(/Config-(\\d+)-Partition/i.exec(x.name)[1]),test(parsed(x))])});
  }
 }
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.p-b.p)));
''',end='')
