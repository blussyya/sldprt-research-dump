"""Combine prior guarded curve and blend readers without changing a source."""
from pathlib import Path
import sys

P,mode=Path(sys.argv[1]),sys.argv[2]
s=(P/'EXP1895/inspect.inc').read_text()
a=s.index(' const accepted=[],withheld=[];')
s=s[:a]+""" const checked=[];
 const declarations=new Map(g.edits.map(e=>[e.type,e.fields]));
 const assertField=(n,f,a,z)=>{
    const ds=declarations.get(n.type),p=ds.findIndex(x=>x.name===f);
    const dd=ds[p], prev=ds[p-1], next=ds[p+1];
    assert(dd.kind==='p'&&dd.count===1&&S.get(n.index+':'+n.name+'.'+prev.name)?.end===a
        &&S.get(n.index+':'+n.name+'.'+next.name)?.start===z);
 };
"""+s[a:]
needle="   const c=chain(n),d=direct(n);"
s=s.replace(needle,needle+"""
   if((f==='attributes_groups'||f==='geometric_owner')&&v===0){
      assertField(n,f,a,z);
      const related=(inbound.get(n.index)??[]).filter(x=>(x[1]==='ATTRIBUTE'||x[1]==='GROUP'||x[1]==='MEMBER_OF_GROUP')
               &&x[2]==='owner');
      const gUsers=byGeo.get(n.index)??[];
      const ring0=ring(n);
      const support=(f==='attributes_groups')?(!related.length&&(d||c)) : (!gUsers.length&&d&&d[0]==='EDGE');
      checked.push([a,z,k,n.index,v,d?.[0]??(c?'BODY-list':null),d?.[2]??c?.[0]??null,
         related.length,gUsers.length,ring0?.length??0,Boolean(support)]);
   }
""")
s=s.replace('return {accepted,withheld};','return {accepted,withheld,checked};')
b=(P/'EXP1900/inspect.inc').read_text()
a=b.index(' const incoming=new Map();')
b=b[:a]+""" const extras=[],bs=new Map(),dss=new Map(g.edits.map(e=>[e.type,e.fields]));
 function supportCheck(n){
    if(bs.has(n.index))return bs.get(n.index);
    const p=refs(n,'surface');
    const supports=p.map(([id],j)=>{
       const a=audit(id);
       return !a.why&&a.rows.some(r=>r[1]===n.index&&r[3]?.[0]==='surface'&&r[3]?.[1]===j)?[id,a.kind]:null;
    });
    const spine=to(n,'spine'),sr=spine?audit(spine.index):null;
    const own=audit(n.index);
    const valid=p.length===2&&p[0][0]!==p[1][0]&&supports.every(Boolean)
          &&sr&&!sr.why&&sr.rows.some(r=>r[1]===n.index&&r[3]?.[0]==='spine')&&!own.why;
    const result=valid?{supports,spine:spine.index,own:own.rows.length}:null;
    bs.set(n.index,result);
    return result;
 }
"""+b[a:]
needle="   const checks=[-4,-2,2,4].map"
j=b.index(needle)
b=b[:j]+"""   if(n.type===56){
     const bound=supportCheck(n);
     const ds=dss.get(n.type),d0=ds.find(v=>v.name===f); assert(d0?.kind===kind);
     let role2=null, info=null;
     if(bound&&['boundary','start','end'].includes(f)&&dependencies.length===(f==='boundary'?2:1)&&dependencies.every(([x])=>x===0)){
        role2='localBlend.'+f+'LiteralNull';info=dependencies.length;
     }else if(bound&&f==='blend_type'&&d0.count===1&&z-a===1){
        const raw=xt.toString('latin1',a,z);assert(raw===n.values[f]);
        if(raw==='R')role2='localBlend.rollingBallTypeCode';
        if(raw==='E')role2='localBlend.cliffEdgeTypeCode';
        info=raw;
     }else if(bound&&f==='thumb_weight'&&d0.count===2&&z-a===16){
        const ws=[xt.readDoubleBE(a),xt.readDoubleBE(a+8)];
        assert(ws.every((x,j)=>Object.is(x,n.values[f][j])));
        if(ws.every(x=>x===1))role2='localBlend.unitThumbWeightPairBE64';
        info=ws.every(x=>x===1);
     }
     if(['boundary','start','end','blend_type','range','thumb_weight'].includes(f))
        extras.push([a,z,k,n.index,role2,bound,info,types]);
   }else if(n.type===59&&f==='boundary'){
     const blend=to(n,'blend'),bound=blend?.type===56?supportCheck(blend):null;
     const value=xt.readInt16BE(a),m=dss.get(n.type)?.find(x=>x.name===f);
     assert(m?.kind==='n'&&m.count===1&&z-a===2&&value===n.values[f]);
     const use=audit(blend?.index),self=audit(n.index);
     const proof=bound&&[0,1].includes(value)&&!use.why&&use.rows.some(r=>r[1]===n.index&&r[3]?.[0]==='blend');
     const chosen=proof?bound.supports[1-value]:null;
     const peers=self.rows.flatMap(r=>{
       const o=N.get(r[1]), ss=refs(o,'surface').map(x=>x[0]);
       return o?.type===38&&ss.length===2&&ss.includes(n.index)?ss.filter(id=>id!==n.index):[];
     });
     extras.push([a,z,k,n.index,proof?'localBlendBound.reversedSupportSelectorBE16':null,bound,
         [value,chosen,peers,self.why],types]);
   }
"""+b[j:]
b=b.replace('return {accepted,withheld};','return {accepted,withheld,extras,scopedChecks:[]} ;')
if mode == 'original':
    b=b.replace('extras.push([a,z,k,n.index,role2,bound,info,types]);',
                'extras.push([a,z,k,n.index,role2,bound,info,types,ctx(a,z,n)]);')
    b=b.replace('[value,chosen,peers,self.why],types]);','[value,chosen,peers,self.why],types,ctx(a,z,n)]);')
    b=b.replace(' const extras=[],bs=', ''' function ctx(a,z,n){
       const q=[-4,-2,2,4].map(d=>{
          const raw=a+d>=0&&z+d<=xt.length&&xt.subarray(a,z).equals(xt.subarray(a+d,z+d));
          return [raw,Boolean(raw&&typed(n,d))];
       });
       assert(!q.some(x=>x[1]));return q;
    }
    const extras=[],bs=''')
if mode == 'net':
    def remove_residual(x):
        x=x[:x.index('const rb=')]+x[x.index('function inspect('):]
        a=x.index(' const r=residual.get(')
        z=x.index(' const N=',a)
        return x[:a]+""" const r=g.spans.filter(s=>want.has(s.label)).map(s=>[s.start,s.end,s.label,s.kind]);
 if(!r.length)return {accepted:[],withheld:[]};
"""+x[z:]
    s=remove_residual(s)
    b=remove_residual(b)
print('const curves=(()=>{'+s+'\nreturn inspect;})();')
print('const blends=(()=>{'+b+'\nreturn inspect;})();')
print('function inspect(xt,g,t,proof){ return {curves:curves(xt,g,t,proof),blends:blends(xt,g,t,proof)}; }')
