from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
k='   rows.push({surface:b.index'
assert s.count(k)==1
s=s.replace(k,'''   const periodicAudit=axes[0].periodic?(()=>{
    const interval={};
    for(const key of ['original_uint','extended_uint','original_vint','extended_vint']){
      const s=span(d,key);assert(s?.kind==='i'&&s.end-s.start===16);
      const v=[xt.readDoubleBE(s.start),xt.readDoubleBE(s.start+8)];
      assert(v.every((x,i)=>Number.isFinite(x)&&Object.is(x,d.values[key][i])));
      interval[key]=v;
    }
    function chain(face){
      const out=[],ls=new Set();let l=face.values.loop;
      while(l&&!ls.has(l)){
        ls.add(l);const loop=N.get(l);assert(loop?.name==='LOOP'&&loop.values.face===face.index);
        const fin=[],seen=new Set();let f=loop.values.fin;
        while(f&&!seen.has(f)){
          seen.add(f);const q=N.get(f);assert(q?.name==='FIN'&&q.values.loop===l);
          const e=N.get(q.values.edge),z=N.get(q.values.curve),o=N.get(q.values.other);
          const native=N.get(e?.values.curve),t=z??native,pl=N.get(o?.values.loop),pf=N.get(pl?.values.face);
          assert(e?.name==='EDGE'&&o?.name==='FIN'&&o.values.edge===e.index&&o.values.other===f&&q.values.sense!==o.values.sense);
          assert(N.get(q.values.forward)?.values.backward===f);
          assert(pf?.name==='FACE');
          fin.push([f,e?.index??null,e?.name??null,native?.name??null,z?.name??null,o?.name==='FIN'&&o.values.other===f,o?.values.loop===l,q.values.sense,q.values.vertex,pf.index,t?.index??null]);
          f=q.values.forward;
        }
        out.push({loop:l,closed:!!fin.length&&f===fin[0][0],fin,vertex:loop.values.vertex??null});
        l=loop.values.next;
      }
      return out;
    }
    return {interval,controls:V.v,knots:axes.map(a=>a.K.v.slice(0,a.nk).flatMap((v,i)=>Array(a.M.v[i]).fill(v))),
      loops:chain(own),shells:[own.values.shell,own.values.front_shell].map(i=>{const sh=N.get(i),r=N.get(sh?.values.region),body=N.get(sh?.values.body??r?.values.body);return [i,sh?.name,r?.index,r?.name,body?.index,body?.name];}),
      closedU:scalar(n,'u_closed','l')};
   })():null;
'''+k)
print(s.replace('rat,dim,\n','rat,dim,periodicAudit,\n'))
