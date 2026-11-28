// Part B: the raw Parasolid nodes behind edge 6075's offset surface and its B-surface basis (field names and values).
const R='/home/user/solidworks-converters',S=require(R+'/src'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2015/0739c559_[HEAD-COVR-MIL1-COMN-00] Facemask & Mouthguard (Master).SLDPRT';
const P=S.readBrep(fs.readFileSync(file)).parsed,m=new Map(P.nodes.map(n=>[n.index,n]));
const show=(n,depth)=>{const v={};for(const [k,x] of Object.entries(n.values||{}))v[k]=Array.isArray(x)&&x.length>12?'['+x.length+' values]':x;console.log(' '.repeat(depth*2)+n.name+' #'+n.index+' '+JSON.stringify(v));};
const off=P.nodes.find(n=>n.name==='OFFSET_SURF'&&n.values.node_id===6329);show(off,0);
const bs=m.get(off.values.surface);show(bs,1);
for(const k of ['nurbs','data'])if(bs.values[k]&&m.get(bs.values[k])){const x=m.get(bs.values[k]);show(x,2);}
// anything else pointing at the B-surface or the offset (attributes, owners)
for(const n of P.nodes)for(const [k,x] of Object.entries(n.values||{}))if((x===bs.index||x===off.index)&&n!==off&&n!==bs&&!['FACE'].includes(n.name)){show(n,1);break;}
