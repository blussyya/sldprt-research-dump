from pathlib import Path
import sys
src,common=map(Path,sys.argv[1:3])
s=src.read_text()
mode=sys.argv[3]
if mode=='net':
    k=' const counts={},edges=[],C=k=>bump(counts,k);'
    assert s.count(k)==1
    s=s.replace(k,k+'\n const precision=[];')
    k="if(out.length){C('confirmedEdges');edges.push([e.index,b,span(e,'curve').start,out]);}"
    assert s.count(k)==1
    s=s.replace(k,k+'''
   if(out.length){
     function precisionFor(n){
       const s=span(n,'tolerance');
       const dec=g.edits.find(t=>t.type===n.type)?.fields.find(f=>f.name==='tolerance');
       if(s)assert(dec?.kind==='f'&&dec.count===1&&dec.transmit!==false);
       else assert(!dec||dec.transmit===false);
       return toleranceRecord(xt,n,s,{});
     }
     const v=[a,p].map(f=>{
       const x=to(f,'vertex');
       const status=ptr(f,'vertex')===0?'literal-null reference':x?.type===18&&ptr(x,'owner')===b?'same-BODY VERTEX':'unbound reference';
       return {fin:f.index,status,pointBound:!!point(f,b),precision:status==='same-BODY VERTEX'?precisionFor(x):null};
     });
     precision.push({edge:precisionFor(e),body:b,vertices:v});
   }
''')
    s=s.replace('return {counts,edges};','return {counts,edges,precision};')
else:
    k=' return {aux:si,owner:'
    assert s.count(k)==1
    s=s.replace(k,''' function precisionFor(x){
    const m=located(x),s=m.spans.get(m.n.index)?.get(x.name+'.tolerance');
    const decl=m.declared.get(m.n.type)?.get('tolerance');
    if(s)assert(!m.le&&decl?.kind==='f'&&decl.count===1&&decl.transmit!==false);else assert(!decl||decl.transmit===false);
    const r=toleranceRecord(m.b,m.n,s,{section:m.section,stream:sections[m.section].stream,expandedDigest:sections[m.section].digest});
    return {...r,id:x.index,source:m.n.index};
 }
 const checked=(f)=>{
    const ref=ptr(f,'vertex').i,x=N.get(ref);
    const status=!ref?'null reference':x?.type===18&&ptr(x,'owner').i===b.index?'same-BODY VERTEX':'unbound reference';
    return {fin:f.index,status,pointBound:!!pointFrom(f,b),precision:status==='same-BODY VERTEX'?precisionFor(x):null};
 };
 return {precision:{edge:precisionFor(es),body:b.index,vertices:[checked(l),checked(r)]},aux:si,owner:''')
print(common.read_text()+s)
