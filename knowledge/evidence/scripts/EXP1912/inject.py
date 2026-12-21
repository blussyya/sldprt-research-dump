from pathlib import Path
import sys
base,band=map(Path,sys.argv[1:])
s=base.read_text()
gate=band.read_text().split('const out=[];\nfor(const [group,root]')[0]
a="const result=[];"
new="""const Build=require(R+'/src/brep/native');
const bandCheck=(()=>{
const hash=sha;
"""+gate+"""
return {check,maps};
})();
const result=[];"""
assert s.count(a)==1
s=s.replace(a,new)
a="    const rads=g.nodes.filter(n=>[31,51,52,53].includes(n.type)&&Number.isFinite(n.values.radius)).map(n=>[n.name,word(n.values.radius)]).sort();"
new=a+"""
    const M=Build.build(g), [F,E,V]=bandCheck.maps(g,by);
    const bands=[];
    for(const face of M.faces.filter(f=>f.surface.type==='cylinder')){
        const v=F.get(face.id), surface=by.get(v?.values.surface), proof=bandCheck.check(face,M,by,F,E,V);
        assert(surface?.type===51&&surface.values.radius>0);
        function rawRadius(n){
           const f=g.spans.find(x=>x.node===n.index&&x.label===n.name+'.radius');
           assert(f.end-f.start===8&&Object.is(bytes.readDoubleBE(f.start),n.values.radius));
           return [n.index,f.start,f.end,exact(n.values.radius).toString(16)];
        }
        const support=rawRadius(surface), faceRole=[v.index,surface.index,support[1],support[2]];
        const rims=[];
        let cursor=v.values.loop;const seen=new Set();
        while(cursor&&!seen.has(cursor)){
           const loop=by.get(cursor),f=by.get(loop?.values.fin),e=by.get(f?.values.edge),o=by.get(f?.values.other),c=by.get(e?.values.curve);
           if(loop?.type!==15||loop.values.face!==v.index||f?.type!==17||f.values.loop!==cursor||
                   f.values.forward!==f.index||f.values.backward!==f.index||o?.type!==17||o.values.other!==f.index||
                   o.values.edge!==e?.index||e?.type!==16||e.values.owner!==face.body||
                   f.values.vertex||o.values.vertex||f.values.curve||o.values.curve||
                   c?.type!==31||c.values.owner!==e.index)break;
           seen.add(cursor);rims.push([cursor,e.index,f.index,o.index,rawRadius(c)]);
           cursor=loop.values.next;
        }
        bands.push({faceRole,proof,radius:support[3],completeTwoRims:!cursor&&rims.length===2,rims});
    }"""
assert s.count(a)==1
s=s.replace(a,new)
s=s.replace('radialCount:rads.length,','bands,radialCount:rads.length,')
print(s,end='')
