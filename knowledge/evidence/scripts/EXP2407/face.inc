function ownFacePairs(g,raw,N,f){
  const V=f.values,lo=N.get(V.loop),su=N.get(V.surface),spans=new Map(
    g.spans.filter(x=>x.node===f.index||x.node===lo?.index).map(x=>[x.node+':'+x.label,x]));
  if(lo?.name!=='LOOP'||lo.values.face!==f.index||!su||su.values.owner!==f.index)return null;
  const fi=N.get(lo.values.fin),ed=N.get(fi?.values.edge),fo=N.get(fi?.values.other);
  if(fi?.name!=='FIN'||fi.values.loop!==lo.index||ed?.name!=='EDGE'||fo?.name!=='FIN'||
     fo.values.other!==fi.index||fo.values.edge!==ed.index)return null;
  function scalar(n,key){
    const w=spans.get(n.index+':'+n.name+'.'+key);
    if(!w||w.start<n.start||w.end>n.end||w.end<=w.start)return null;
    const le=g.header.littleEndian;
    if(w.kind==='d'&&w.end-w.start===4){
      const q=le?raw.readInt32LE(w.start):raw.readInt32BE(w.start);
      return q===n.values[key]?q:null;
    }
    if(w.kind!=='p')return null;
    const u=le?raw.readInt16LE(w.start):raw.readInt16BE(w.start);
    const q=u>0?u-1:w.end-w.start===4?
      (le?raw.readInt16LE(w.start+2):raw.readInt16BE(w.start+2))*32767-u-1:null;
    return q===n.values[key]?q:null;
  }
  const loop=scalar(f,'loop'),surf=scalar(f,'surface'),fin=scalar(lo,'fin'),id=scalar(lo,'node_id');
  if([loop,surf,fin].some(v=>!Number.isSafeInteger(v)||v<=1))return null;
  return {
    surfaceLoop:[surf,loop],surfaceFin:[surf,fin],loopFin:[loop,fin],
    surfaceLoopId:id>1?[surf,id]:null,loopIdFin:id>1?[id,fin]:null,
  };
}
