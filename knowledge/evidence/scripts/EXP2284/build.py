from pathlib import Path
import sys
s,d,t=map(Path,sys.argv[1:])
for mode in ('original','net'):
    p=s/'EXP2012'/f'{mode}-candidates.py'
    x=p.read_text()
    anchor='atom=atom,face=face'
    assert x.count(anchor)==1
    x=x.replace(anchor,anchor+',gapWords=[[j,int.from_bytes('+('B' if mode=='original' else 'b')+'[a+j:a+j+4],"little",signed=True)] for j in range(z-a-3)]')
    (t/(mode+'.py')).write_text(x)
p=s/'EXP2012/check-native.cjs';a=p.read_text()
a=a.replace('const out=[];', 'const out=[];\n'+(d/'body.inc').read_text())
a=a.replace('.out.map(q=>sha(q.body))','.out.map(q=>Buffer.from(q.body))').replace('dig.push(sha(chain.out[0].body))','dig.push(Buffer.from(chain.out[0].body))')
a=a.replace("const x=p.parsed;", "const bytes=digest[kind][p.idx];if(!bytes)continue;\n            const x=p.parsed;")
a=a.replace("digest:digest[kind][p.idx],atom:b.atom","digest:sha(bytes),metadata:rawBodyWords(x,bytes,b.ptr),atom:b.atom")
i=a.index('      const tests=[...q.triples')
j=a.index('\n    }\n}',i)
a=a[:i]+"""
      const owner=faces.length===1?faces[0][0]:null;
      const study={h,c:q.c,i:q.i,cfg:q.cfg,a:q.a,z:q.z,footers:faces.length};
      if(owner){
        const [atom,modifier,member]=owner.metadata;
        assert.equal(atom,q.atom);assert.equal(member,1);
        study.primary=owner.kind==='primary';
        const references=[];
        for(const [scope,items]of index)
          for(const b of items)if(b!==owner&&b.metadata[1]!==null)references.push({
              sameConfig:scope===q.cfg,values:b.metadata,
          });
        const W=new Map(q.gapWords);
        study.candidateOffsets=W.size;
        study.distinctPositiveModifier=modifier!==null&&modifier>1&&modifier!==q.atom;
        study.modifierComparableSameCfg=references.filter(x=>x.sameConfig).length;
        study.modifierComparableSibling=references.filter(x=>!x.sameConfig).length;
        study.modifierEqualSibling=references.filter(x=>!x.sameConfig&&x.values[1]===modifier).length;
        study.modifierEqualSameCfg=references.filter(x=>x.sameConfig&&x.values[1]===modifier).length;
        study.ownAtomOffsets=[];
        study.ownModifierOffsets=[];
        study.ownAtomModifierPairs=[];
        study.allBodyAtomModifierPairs=0;
        study.shiftedPairReads=0;
        for(const [o,v]of W){
          if(v===atom)study.ownAtomOffsets.push(o);
          if(study.distinctPositiveModifier&&v===modifier)study.ownModifierOffsets.push(o);
          if(study.distinctPositiveModifier&&((v===atom&&W.get(o+4)===modifier)||(v===modifier&&W.get(o+4)===atom))){
            study.ownAtomModifierPairs.push(o);
            for(const t of [-4,-2,2,4])
              study.shiftedPairReads+=Number(W.get(o+t)===v&&W.get(o+t+4)===W.get(o+4));
          }
          study.allBodyAtomModifierPairs+=references.filter(x=>x.values[0]!==null&&x.values[1]>1&&x.values[0]!==x.values[1]&&
            ((v===x.values[0]&&W.get(o+4)===x.values[1])||(v===x.values[1]&&W.get(o+4)===x.values[0]))).length;
        }
        if(study.ownModifierOffsets.length){
          study.modifierWitness={nativeFrame:owner.digest,nativeBody:owner.ptr,modifierEqualsLeftFeature:modifier===q.fid,
            shiftedOwnModifier:study.ownModifierOffsets.flatMap(o=>[-4,-2,2,4].map(j=>Number(W.get(o+j)===modifier))),
            differentBodyModifierAtHit:references.filter(x=>x.values[1]===modifier).length};
        }
        study.literalOneBeforeAtom=W.get(q.z-q.a-4)===1;
      }
      out.push(study);
"""+a[j:]
(t/'native.cjs').write_text(a)
