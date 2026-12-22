 for(const r of q){
    const e=phys[r.i],b=read(e),m=/(?:^|\/)Config-(\d+)-ResolvedFeatures$/i.exec(e.name);
    assert(m&&Number(m[1])===r.cfg&&hash(b)===r.digest&&r.z-r.a===32);
    const a=r.a,z=r.z,L=b.readUInt32LE(a-8)+':'+b.readUInt32LE(a-4),
        R=b.readUInt32LE(z+8)+':'+b.readUInt32LE(z+12);
    const own=phys.filter(x=>x.name===e.name.replace(/-ResolvedFeatures$/i,'-Partition')||
      r.cfg===0&&phys.filter(n=>/(?:^|\/)Config-\d+-ResolvedFeatures$/i.test(n.name)).length===1&&/^(?:Contents\/)?Partition$/i.test(x.name));
    const sib=phys.filter(x=>/(?:^|\/)Config-\d+-Partition$/i.test(x.name)&&!own.includes(x));
    const words=Array.from({length:29},(_,j)=>b.readUInt32LE(a+j));
    function result(states,takeSibling){
       const o={states:states.length,left:0,right:0,primary:0,rollback:0,roles:[0,0,0,0],
            rivals:[0,0,0,0],shifts:[0,0,0,0],bothAttributesAndOwner:0,noRivalTriple:0};
       const found=new Set(), namespaces=new Set();
       for(const [j,step,M,sourceCfg] of states){
          const n=M.get(L)??[],s=L!==R?M.get(R)??[]:[];
          o.left+=n.length>0;o.right+=s.length>0;
          const alt=[...M].filter(([k])=>k!==L).flatMap(([,x])=>x);
          const tests=n.flatMap(x=>words.flatMap((w,i)=>x.slice(0,4).map((v,k)=>w===v&&w>1?[i,k]:null).filter(Boolean)));
          for(const [p,k] of tests){
              o.roles[k]++;found.add(p+':'+k);
              o.rivals[k]+=alt.some(x=>x[k]===words[p]);
              o.shifts[k]+=[-4,-2,2,4].filter(d=>p+d>=0&&p+d<words.length&&n.some(x=>x[k]===words[p+d])).length;
          }
          if(tests.length&&sourceCfg!==undefined)namespaces.add(sourceCfg);
          if(tests.length){o.primary+=j===0&&step===null;o.rollback+=step!==null;}
          // A single coincident integer cannot identify an attribute. Require
          // its transport ID, its typed INT_VALUES ID and the same actual owner.
          for(const x of n){
              if(new Set(x.slice(0,3)).size!==3||Math.min(...x.slice(0,3))<=1)continue;
              const choices=x.slice(0,3).map(w=>words.flatMap((v,p)=>v===w?[p]:[]));
              if(!choices.every(a=>a.length))continue;
              if(!choices[0].some(u=>choices[1].some(v=>choices[2].some(w=>Math.min(Math.abs(u-v),Math.abs(u-w),Math.abs(v-w))>=4))))continue;
              o.bothAttributesAndOwner++;
              o.noRivalTriple+=!alt.some(y=>y.slice(0,3).every(w=>words.includes(w)));
          }
       }
       o.hits=Array.from(found).sort();o.matchingSiblingConfigs=Array.from(namespaces).sort((a,b)=>a-b);return o;
    }
    out.push({...r,sameStamp:L===R,own:result(own.length===1?parsed(own[0]):[]),siblings:result(sib.flatMap(src=>parsed(src).map(row=>[...row,Number(/Config-(\d+)-Partition/i.exec(src.name)[1])])),true)});
 }
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
