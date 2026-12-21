 const scope={supports:{},bSplineSurfaces:g.nodes.filter(n=>n.type===124).length,
    bodyTypes:{},intersections:0, withDirectSpline:[], unresolved:0, compactSupports:{}};
 for(const n of g.nodes)if(n.type===12){ const t=n.values.body_type??'absent'; scope.bodyTypes[t]=(scope.bodyTypes[t]??0)+1; }
 function classify(target){
    return target===0?'literalNull':P.get(target)?.name??'unresolved';
 }
 for (const n of g.nodes) if(n.type===38){
    scope.intersections++;
    const targets=refs(n,'surface');
    assert(targets.length===2);
    const names=targets.map(classify);
    for(const k of names){
       scope.supports[k]=(scope.supports[k]??0)+1;
       scope.unresolved+=Number(k==='unresolved');
    }
    if(names.includes('B_SURFACE'))scope.withDirectSpline.push([n.index,names]);
 }
 for(const c of C){
    const n=P.get(c.index);
    const s=refs(n,'surface'),h=ref(n,'chart'),d=ref(n,'intersection_data');
    assert(s.every((x,i)=>x===c.surfaces[i].index)&&h?.index===c.chart.index&&d?.name==='INTERSECTION_DATA');
    for(const k of s.map(classify))scope.compactSupports[k]=(scope.compactSupports[k]??0)+1;
 }
