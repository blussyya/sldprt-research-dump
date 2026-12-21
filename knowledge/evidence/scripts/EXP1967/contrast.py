"""Read same-configuration ordinary node types as a competing namespace control."""
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
pos='let oleLib;'
assert s.count(pos)==1
s=s.replace(pos,pos+'\nconst seenOrdinary=new Map();')
target='    const data=inspect(xt,g,t,proof);'
assert s.count(target)==1
sample=r"""    const scope=h+':'+config;
    if(!seenOrdinary.has(scope)){
      const A=(oleLib??=library(R,S)).archive(raw);
      const names=A.names.filter(n=>{
        const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);
        return m&&Number(m[1]??0)===config;
      });
      let q={state:'noUniqueOrdinaryPartition',legacyTypes:[]};
      if(names.length===1){
        const rawPartition=A.read(names[0]),s=P.sections(rawPartition,0,codec),first=s.out?.[0];
        q={state:'unprovedOrdinaryPartition',legacyTypes:[]};
        if(!s.error&&first?.kind==='partition'){
          const bytes=Buffer.from(first.body),g=X.parse(bytes,true);
          if(!g.error&&g.terminated&&g.consumed===g.total&&!g.header.littleEndian){
            const compared=inspect(bytes,g);
            q={state:'typedOrdinaryPartition',digest:sha(bytes),
                legacyTypes:[4,5,6].map(i=>[i,g.nodes.find(n=>n.index===i)?.type??null]),
                bodyCount:compared.bodies.length,worldLists:compared.worldLists};
          }
        }
      }
      seenOrdinary.set(scope,q);
    }
    data.otherNamespace=seenOrdinary.get(scope);
"""
s=s.replace(target,target+'\n'+sample)
print(s,end='')
