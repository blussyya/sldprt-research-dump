    let own=0,second=0,both=[];
    for(const x of nodes.values()){
      const o=nodes.get(x.values?.owner);
      if(x.type!==81||![14,16].includes(o?.type))continue;
      const d=nodes.get(x.values.definition),m=nodes.get(d?.values?.identifier);
      const label=Array.isArray(m?.values.string)?m.values.string.join(''):m?.values.string;
      if(d?.type!==80||m?.type!==79||label!==(o.type===14?'FACE_ID_2001':'EDGE_ID_2001'))continue;
      const v=x.values.fields.map(k=>nodes.get(k)).filter(k=>k?.type===82);
      if(v.length!==1||v[0].values.values.length<5)continue;
      const z=v[0].values.values;
      const a=z[1]===candidate[0],b=z[2]===candidate[1];
      own+=Number(a);second+=Number(b);
      if(a&&b)both.push({node:v[0].index,a:v[0].start,count:z.length,deltaNode:dyn(v[0]),attributes:x.index,owner:o.index,kind:label});
    }
    names.push({id,fork,featureOnlyOrPair:own,secondOnlyOrPair:second,both});
