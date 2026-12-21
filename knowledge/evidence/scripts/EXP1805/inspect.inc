function inspect(xt,g){
 const N=new Map(g.nodes.map(n=>[n.index,n])),spans=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const indexes=g.spans.filter(s=>s.label==='node_index'), ix=new Map(g.nodes.map((n,i)=>[n.index,indexes[i]]));
 const rows=[], counts={}, refUse=new Map();
 for(const n of g.nodes.filter(n=>n.type===38))for(const k of ['chart','intersection_data']){
  const id=n.values[k], key=k+':'+id;refUse.set(key,(refUse.get(key)??0)+1);
 }
 const span=(n,k)=>n?spans.get(n.index+':'+n.name+'.'+k):null;
 function word(a){
   if(a<0||a+2>xt.length)return null;
   const lo=xt.readInt16BE(a);
   if(!lo)return null;if(lo>0)return [lo-1,2];
   if(a+4>xt.length)return null;
   const hi=xt.readInt16BE(a+2);return hi>0?[hi*32767-lo-1,4]:null;
 }
 function bind(n){
  const i=ix.get(n.index),p=word(i.start);return p&&p[0]===n.index&&p[1]===i.end-i.start&&i.value===n.index&&xt.readInt16BE(n.start)===n.type;
 }
 function ptr(n,k,m){
  const s=span(n,k);if(s?.kind!=='p'||s.start<n.start||s.end>n.end)return null;
  const x=m===1?[n.values[k]]:n.values[k];
  if(x.length!==m)return null;
  const out=[];let at=s.start;
  for(const expect of x){
   const z=word(at);
   if(!z||z[0]!==expect)return null;out.push([at,at+z[1],z[0]]);at+=z[1];
  }
  return at===s.end?out:null;
 }
 function checked(n,k,w,type){
  const s=span(n,k);if(s?.kind!==type||s.end-s.start!==w||s.start<n.start||s.end>n.end)return null;
  const val=w===4?xt.readInt32BE(s.start):type==='c'?String.fromCharCode(xt[s.start]):xt[s.start];
  return n.values[k]===val?[s.start,s.end,val]:null;
 }
 const supports=new Set([50,51,52,53,54,56,59,60,67,68,124]);
 const inc=(k,n=1)=>bump(counts,k,n);
 for(const n of g.nodes.filter(n=>n.type===38)){
  inc('intersections');
  const c=N.get(n.values.chart),i=N.get(n.values.intersection_data),a=N.get(n.values.start),z=N.get(n.values.end);
  if(c?.type!==40||i?.name!=='INTERSECTION_DATA'||a?.type!==41||z?.type!==41){inc('typedChildRefusal');continue;}
  const sm=n.values.surface.map(k=>N.get(k));
  if(sm.length!==2||sm.some(k=>!k||!supports.has(k.type))||sm[0].index===sm[1].index){inc('typedSupportRefusal');continue;}
  if(refUse.get('chart:'+c.index)!==1||refUse.get('intersection_data:'+i.index)!==1){inc('sharedChartOrData');continue;}
  const list=['chart','start','end','intersection_data'].map(k=>ptr(n,k,1)?.[0]),s=ptr(n,'surface',2);
  const sense=checked(n,'sense',1,'c'),code=checked(i,'uv_type',1,'u'),count=checked(c,'chart_count',4,'d');
  const hv=span(c,'hvec'),v=span(i,'values');
  if(!s||!sense||!code||!count||!hv||!v||list.some(r=>!r)||![n,c,i,a,z,...sm].every(bind)){inc('rawFieldRefusal');continue;}
  if(count[2]<2||hv.end-hv.start!==24*count[2]||(v.end-v.start)%8!==0){inc('countRefusal');continue;}
  const words=(v.end-v.start)/8,t=code[2],extra=words-count[2]*(t===4?4:2);
  if(t===4?!(extra===0||(extra===4&&z.values.type==='T')):!(t===3&&extra===0)){inc('compactShapeRefusal');continue;}
  if(t===3&&sm[0].name!=='BLEND_BOUND'){inc('narrowSupportRefusal');continue;}
  const all=[[n,'chart',list[0]],[n,'start',list[1]],[n,'end',list[2]],[n,'intersection_data',list[3]],
    [n,'surface0',s[0]],[n,'surface1',s[1]],[n,'sense',sense],[i,'uv_type',code],[c,'chart_count',count]];
  const fields=[];
  for(const [p,k,r] of all){
   const pflag=k!=='sense'&&k!=='uv_type'&&k!=='chart_count';
   const controls=[];
   for(const d of [-4,-2,2,4]){
    if(r[0]+d<p.start||r[1]+d>p.end)continue;
    const a=r[0]+d,t=pflag?word(a):null;
    const v=pflag?Boolean(t&&t[0]===r[2]&&t[1]===r[1]-r[0]):k==='sense'?String.fromCharCode(xt[a])===r[2]:k==='uv_type'?xt[a]===r[2]:xt.readInt32BE(a)===r[2];
    const id=ix.get(p.index),w=word(id.start+d);
    const nflag=p.start+d>=0&&p.start+d+2<=xt.length&&xt.readInt16BE(p.start+d)===p.type;
    controls.push([d,v,Boolean(v&&nflag&&w&&w[0]===p.index&&w[1]===id.end-id.start)]);
   }
   fields.push([k,p.index,r,controls]);
  }
  inc('qualified');inc('code'+t+'.extra'+extra);
  inc('sense.'+sense[2]);inc('limitPair.'+a.values.type+z.values.type);
  if(a.index===z.index)inc('sameStartEndNode');
  rows.push({curve:n.index,chart:c.index,data:i.index,limit:[a.index,z.index],surfaceOrder:sm.map(x=>[x.index,x.name]),
   chartRange:[hv.start,hv.end],dataRange:[v.start,v.end],count:count[2],uvType:t,extraWords:extra,fields});
 }
 return rows.length||counts.intersections?{counts,rows}:null;
}
