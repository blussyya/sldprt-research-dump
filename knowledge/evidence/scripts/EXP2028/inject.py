"""Require independent chart and companion ownership in the two raw readers."""
from pathlib import Path
import sys

mode = sys.argv[1]
s = Path(sys.argv[2]).read_text()
if mode == 'original':
    key = ' const curves=[];'
    assert s.count(key) == 1
    s = s.replace(key, """ const incoming=new Map();
 for(const owner of g.nodes)for(const ptr of owner.pointers){
   if(!incoming.has(ptr.target))incoming.set(ptr.target,[]);
   incoming.get(ptr.target).push([owner.index,ptr.field]);
 }
 const curves=[];
 """.replace(' for(const c of [])void c;\n',''))
    key = 'kind,count,chart,data,controls,carriers});'
    assert s.count(key) == 1
    s = s.replace(key, """kind,count,chart,data,controls,carriers,
      unique:JSON.stringify(incoming.get(h.index))===JSON.stringify([[n.index,'chart']])&&
      JSON.stringify(incoming.get(a.index))===JSON.stringify([[n.index,'intersection_data']])});""")
else:
    assert mode == 'net'
    key = "    C.push({index:c.index,chart:{"
    assert s.count(key) == 1
    s = s.replace(key, """    const owners=incoming.get(a.index);
    const unique=JSON.stringify(owners)===JSON.stringify([['INTERSECTION',c.index,'chart']]);
    const fields=[[c,'chart'],[c,'intersection_data'],[c,'surface']];
    for(const [m,k] of fields){
      const s=spans.get(m.index+':'+m.name+'.'+k);
      assert(s?.kind==='p');
      let p=s.start;
      for(const v of Array.isArray(s.value)?s.value:[s.value]){
        const lo=xt.readInt16BE(p);
        assert(lo);
        const hi=lo<0?xt.readInt16BE(p+2):null;
        assert(hi===null||hi>0);
        assert.equal(lo>0?lo-1:hi*32767-lo-1,v);
        p+=lo>0?2:4;
      }
      assert.equal(p,s.end);
    }
    C.push({index:c.index,unique,chart:{""")
print(s,end='')
