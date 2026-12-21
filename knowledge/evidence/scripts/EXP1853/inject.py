from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
c=Path(sys.argv[2]).read_text()
a=s.index('function inspect(xt,g,t,proof){');b=s.index('let oleLib;',a)
s=s[:a]+c+s[b:]
key='    const data=inspect(xt,g,t,proof);'
assert s.count(key)==1
x=r"""    function ordinaryForConfig(proof){
      const k=proof.h+':'+proof.config;
      if(snap.has(k))return snap.get(k);
      const A=(oleLib??=library(R,S)).archive(raw);
      const names=A.names.filter(n=>{
        const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);
        return m&&Number(m[1]??0)===proof.config;
      });
      let q={state:'noUniquePrimaryStream'};
      if(names.length===1){
        const b=A.read(names[0]),p=P.sections(b,0,codec),first=p.out?.[0];
        q={state:'unprovedPrimaryFrame'};
        if(!p.error&&first?.kind==='partition'){
          const bytes=Buffer.from(first.body),gg=X.parse(bytes,true);
          if(!gg.error&&gg.terminated&&gg.total===gg.consumed&&!gg.header.littleEndian)
            q={state:'checkedSameNumericPartition',digest:sha(bytes),bytes,g:gg};
        }
      }
      snap.set(k,q);return q;
    }
    ordinary=ordinaryForConfig;
"""
s=s.replace(key,x+key)
print(s.replace('const snap=new Map();','const snap=new Map();\nlet ordinary;'),end='')
