from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
s=s.replace(' const all=g.nodes.filter',' const codes=[];\n const all=g.nodes.filter',1)
a='   rows.push({surface:'
assert s.count(a)==1
s=s.replace(a,'''   const decData=g.edits.find(x=>x.type===d.type);
   assert(d.type===125&&n.type===126&&b.type===124&&directFace);
   const bounds=axes.map(a=>{
     const k=a.K.v.slice(0,a.nk).flatMap((v,i)=>Array(a.M.v[i]).fill(v));
     assert(k[a.p]<k[a.nc]);
     return [k[a.p],k[a.nc]];
   });
   const equals=(v,k)=>[0,1].every(i=>Object.is(v[i],k[i]));
   const slots=[];
   for(const phase of ['original','extended'])for(const [i,axis] of ['u','v'].entries()){
     const key=phase+'_'+axis+'int',f=decData?.fields.find(x=>x.name===key),q=span(d,key);
     assert(f?.kind==='i'&&f.count===1&&f.transmit!==false);
     assert(q?.kind==='i'&&q.end-q.start===16&&q.start>=d.start&&q.end<=d.end);
     const v=[xt.readDoubleBE(q.start),xt.readDoubleBE(q.start+8)];
     assert(v.every((x,j)=>Number.isFinite(x)&&Object.is(x,q.value[j])&&Object.is(x,d.values[key][j])));
     assert(v[0]<v[1]);
     const own=equals(v,bounds[i]),other=equals(v,bounds[1-i]);
     const reverse=equals(v,bounds[i].slice().reverse());
     const relative=v.map((x,j)=>x<bounds[i][j]?-1:x>bounds[i][j]?1:0);
     const shifts=[-4,-2,2,4].map(k=>q.start+k>=d.start&&q.end+k<=d.end?Number(
       Object.is(xt.readDoubleBE(q.start+k),v[0])&&Object.is(xt.readDoubleBE(q.start+k+8),v[1])):null);
     slots.push([key,q.start,q.end,own,other,reverse,relative,shifts,axes[i].periodic,axes[1-i].periodic]);
   }
   assert(slots.every((x,i)=>i===0||slots[i-1][2]===x[1]));
   codes.push({surface:b.index,nurbs:n.index,data:d.index,face:own.index,slots});
'''+a)
print(s.replace('return {counts,associations:', 'return {codes,counts,associations:'))
