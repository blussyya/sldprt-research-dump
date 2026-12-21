from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
s=s.replace(' const all=g.nodes.filter',' const codes=[];\n const all=g.nodes.filter',1)
a='   rows.push({surface:'
assert s.count(a)==1
s=s.replace(a,'''   const decData=g.edits.find(x=>x.type===d.type);
   for(const [i,ax] of ['u','v'].entries()){
     const a=axes[i], k=a.K.v.slice(0,a.nk).flatMap((v,j)=>Array(a.M.v[j]).fill(v));
     const lo=k[a.p],hi=k[a.nc],closed=scalar(n,ax+'_closed','l');
     assert(lo<hi);
     for(const phase of ['original','extended']){
       const valueName=phase+'_'+ax+'int', iv=span(d,valueName), saved=d.values[valueName];
       if(iv) assert(iv.kind==='i'&&iv.end-iv.start===16&&saved.length===2);
       for(const [j,side] of ['start','end'].entries()){
         const name=phase+'_'+ax+'_'+side, m=span(d,name);
         if(!m){codes.push({surface:b.index,data:d.index,name,absent:true});continue;}
         const df=decData?.fields.find(x=>x.name===name);
         assert(df?.kind==='c'&&df.count===1&&m.kind==='c'&&m.end===m.start+1&&m.start>=d.start&&m.end<=d.end);
         const marker=String.fromCharCode(xt[m.start]);
         assert(marker===m.value&&marker===d.values[name]);
         let status='absent', relation=null, bound=null, order=null;
         if(iv){
           const x=xt.readDoubleBE(iv.start+j*8);
           assert(Object.is(x,saved[j])||(saved[j]===null&&xt.readBigUInt64BE(iv.start+j*8)===0xc2bc928f996e0000n));
           status=saved[j]===null?'binary64 null':Number.isFinite(x)?'finite':'nonfinite';
           if(status==='finite'){relation=x<lo?'below':x>hi?'above':x===lo?'lower':x===hi?'upper':'interior';bound=x===(j?hi:lo);}
           if(saved.every(Number.isFinite))order=saved[0]<saved[1]?'increasing':saved[0]===saved[1]?'equal':'decreasing';
         }
         codes.push({surface:b.index,data:d.index,name,offset:m.start,marker,status,relation,bound,order,periodic:a.periodic,closed});
       }
     }
   }
'''+a)
print(s.replace('return {counts,associations:', 'return {codes,counts,associations:'))
