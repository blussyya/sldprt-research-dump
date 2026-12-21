from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
old='   rows.push({surface:b.index'
assert s.count(old)==1
new="""   const hooks=['shell','front_shell'].map(k=>N.get(pointer(own,k)?.value));
   const ownerIds=new Set(),regions=[];
   let failed=!directFace;
   for(const sh of hooks){
     if(sh?.type!==13){failed=true;continue;}
     for(const k of ['body','region']){
       const s=pointer(sh,k);
       if(!s?.value)continue;
       const n=N.get(s.value);
       if(k==='body'){
         if(n?.type!==12){failed=true;continue;}
         ownerIds.add(n.index);
       }else{
         const root=n?.type===19?N.get(pointer(n,'body')?.value):null;
         if(root?.type!==12){failed=true;continue;}
         ownerIds.add(root.index);regions.push(n.index);
       }
     }
   }
   let body=null,members=[];
   if(!failed&&ownerIds.size===1){
     [body]=ownerIds;
     for(const a of g.nodes)if(a.type===81&&pointer(a,'owner')?.value===body){
       const def=N.get(pointer(a,'definition')?.value),id=N.get(pointer(def,'identifier')?.value);
       if(def?.name!=='ATTRIB_DEF'||id?.type!==79||Array.from(id.values.string??[]).join('')!=='BODY_IN_LIGHTWEIGHT_PERM')continue;
       const sv=span(id,'string');assert(xt.subarray(sv.start,sv.end).toString('latin1')==='BODY_IN_LIGHTWEIGHT_PERM');
       const f=span(a,'fields');
       let cursor=f.start;const refs=[];
       for(const expected of a.values.fields){
         const q=ptr(cursor);assert(q&&q[0]===expected);cursor+=q[1];if(expected)refs.push(expected);
       }
       assert(cursor===f.end);
       const v=refs.length===1?N.get(refs[0]):null;
       const w=v&&span(v,'values');
       if(v?.type!==82||v.values.values.length!==1||w?.end-w?.start!==4){members.push([a.index,null,null]);continue;}
       const val=xt.readInt32BE(w.start);assert(val===v.values.values[0]);
       members.push([a.index,w.start,val]);
     }
   }
"""
assert s.count('rat,dim,\n')==1
print(s.replace(old,new+old).replace('rat,dim,\n','rat,dim,witness:[body,hooks.map(q=>q?.index??null),regions,members],\n'),end='')
