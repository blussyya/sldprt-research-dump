from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
q=' const N=new Map(),F=new Map(),root=[];'
assert s.count(q)==1
s=s.replace(q,''' const N=new Map(),F=new Map(),root=[],actionAudit=[];
 const actionDefs=g.edits.find(e=>e.type===80)?.fields??[];
''')
q="   F.set(n.index,field(n,'field_names'));"
assert s.count(q)==1
s=s.replace(q,q+'''
   const a=spans.get(n.index+':ATTRIB_DEF.actions'),b=spans.get(n.index+':ATTRIB_DEF.legal_owners');
   const c=actionDefs.find(d=>d.name==='actions'),e=actionDefs.find(d=>d.name==='legal_owners');
   assert(n.type===80&&c?.kind==='u'&&c.count===8&&a?.kind==='u'&&a.end-a.start===8
          &&e?.kind==='l'&&b?.kind==='l'&&b.end-b.start===e.count&&a.start>=n.start&&b.end<=n.end);
   const f=F.get(n.index);assert(f&&a.end===f.start&&f.end===b.start);
   const id=nodes.get(n.index);
   const words=Array.from(xt.subarray(a.start,a.end));
   assert(JSON.stringify(words)===JSON.stringify(a.value)&&JSON.stringify(words)===JSON.stringify(n.values.actions));
   const masks=Array.from(xt.subarray(b.start,b.end));
   assert(masks.every((v,i)=>(v===0||v===1)&&Boolean(v)===b.value[i]));
   const shifts=[-4,-2,2,4].flatMap(h=>{
       if(a.start+h<n.start||a.end+h>n.end)return [];
       const w=ptr(id.start+h),matches=xt.subarray(a.start+h,a.end+h).equals(xt.subarray(a.start,a.end));
       const bound=xt.readInt16BE(n.start+h)===n.type&&w?.[0]===n.index&&w?.[1]===id.end-id.start;
       return [[h,matches,matches&&bound]];
   });
   actionAudit.push([n.index,a.start,a.end,b.start,b.end,words,shifts]);
''')
s=s.replace('return {counts,root,origin,ordered,','return {actionAudit,counts,root,origin,ordered,')
print(s,end='')
