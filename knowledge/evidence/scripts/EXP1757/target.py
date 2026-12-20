from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
start=s.index('const files=new Map();')
end=s.index('const captured=',start)
s=s[:start]+"""const old=new Set(previous.rows.map(x=>[...x.slice(0,4),x[7],x[8]].join(':')));
assert(old.size===39);
const files=new Map();
for(const f of JSON.parse(fs.readFileSync(process.env.CHARTS)).frames){
 for(const r of f.records){
  if(r.uvType!==4||r.surfaceOrder.map(x=>x[1]).sort().join()!=='B_SURFACE,PLANE')continue;
  const slot=r.surfaceOrder.findIndex(x=>x[1]==='B_SURFACE');
  const planeSlot=1-slot, surface=r.surfaceOrder[slot][0];
  for(let row=0;row<r.sampleCount;row++){
   if(old.has([f.h,f.stream,f.frame,r.curve,slot,row].join(':')))continue;
   const a=r.dataRange[0]+row*32+slot*16,p=r.dataRange[0]+row*32+planeSlot*16;
   const line={i:f.stream,j:f.frame,c:r.curve,chart:r.chart,data:r.data,surface,slot,row,a,z:a+16,planePair:[p,p+16],
      sd:f.streamDigest,ed:f.expandedDigest,config:f.config,
      publishedExactPlaneReconstruction:(r.exactPlaneReconstructionRows[row]??[]).includes(planeSlot)};
   if(!files.has(f.h))files.set(f.h,[]);
   files.get(f.h).push(line);
  }
 }
}
"""+s[end:]
old="const peer=supported[0],x=chart.raw,peerCheck={};"
assert s.count(old)==1
s=s.replace(old,"const peer=supported[1-t.slot],x=chart.raw,peerCheck={};")
s=s.replace("peer:[supported[0].index,supported[0].name]","peer:[supported[1-t.slot].index,supported[1-t.slot].name]")
old="normal:words(...oSpan(peer,'normal')),"
assert s.count(old)==1
s=s.replace(old,"""normal:words(...oSpan(peer,'normal')),
        x_axis:words(...oSpan(peer,'x_axis')),planeUV:words(...t.planePair),publishedExactPlaneReconstruction:t.publishedExactPlaneReconstruction,""")
s=s.replace("maxBuffer:2**20","maxBuffer:32*2**20")
s=s.replace("label='unroundedSplinePlaneDot:'+q.sign;","label=q.status==='tested'?'unroundedSplinePlaneDot:'+q.sign:q.status;")
old="""  const faces=[p,f].map(y=>ref(ref(y,'loop'),'face'));"""
assert s.count(old)==1
s=s.replace(old,"""  const pair=[p,f],loops=pair.map(y=>ref(y,'loop'));
  const faces=loops.map(y=>ref(y,'face'));
  for(let j=0;j<2;j++){
    const l=loops[j],fin=pair[j];
    if(l?.type!==15)continue;
    let fp=ref(l,'fin');const seen=new Set();
    while(fp?.type===17&&!seen.has(fp.index)&&get(fp,'loop')===l.index){
      const next=ref(fp,'forward');
      if(get(next,'backward')!==fp.index)break;
      seen.add(fp.index);fp=next;
    }
    if(get(l,'fin')!==fp?.index||!seen.has(fin.index))faces[j]=null;
  }""")
old="""  const {g,bytes,offset}=it,ns=new Map(g.nodes.map(n=>[n.index,n]));
  const spans=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));"""
new="""  const {g,bytes,offset}=it;
  it.nodeMap??=new Map(g.nodes.map(n=>[n.index,n]));
  it.spanMap??=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
  const ns=it.nodeMap,spans=it.spanMap;"""
assert s.count(old)==1
print(s.replace(old,new))
