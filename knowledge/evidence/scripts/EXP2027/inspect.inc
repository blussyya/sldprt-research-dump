const res=fs.readFileSync(process.env.RESIDUAL);
assert.equal(sha(res),'6e1cfd0cd6f914e9f98066c45ed46a4fc549105a67afbdb94026e53794169a04');
const residual=new Map(res.toString('utf8').trimEnd().split('\n').map(s=>{
 const [h,i,j,r]=JSON.parse(s);return [key(h,i,j),r.filter(x=>x[2].startsWith('FIN.'))];
}));
assert.equal(residual.size,289);
function inspect(xt,g,t,proof){
 const r=residual.get(key(proof.h,t.stream,t.frame));assert(r);
 if(!r.length)return null;
 const S=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const nodeIds=g.spans.filter(s=>s.label==='node_index');
 const I=new Map(g.nodes.map((n,j)=>[n.index,nodeIds[j]]));
 const N=new Map(g.nodes.map(n=>[n.index,n])), fin=g.spans.find(s=>s.start===r[0][0]&&s.label===r[0][2]),f=N.get(fin.node);
 const req=(node,k,kind='p')=>{
   assert(node);
   const s=S.get(node.index+':'+node.name+'.'+k),id=I.get(node.index);
   assert(s?.kind===kind&&s.start>=node.start&&s.end<=node.end);
   assert(xt.readInt16BE(node.start)===node.type);
   function readPointer(a){
    const v=xt.readInt16BE(a);
    if(v>0)return [v-1,2];
    const h=xt.readInt16BE(a+2);assert(v<0&&h>0);
    return [h*32767-v-1,4];
   }
   assert.deepEqual(readPointer(id.start),[node.index,id.end-id.start]);
   const w=kind==='p'?readPointer(s.start):[String.fromCharCode(xt[s.start]),1];
   assert.deepEqual(w,[node.values[k],s.end-s.start]);
   return [w[0],s];
 };
 const p=(n,k)=>req(n,k)[0],to=(n,k)=>{const j=p(n,k);if(!j)return undefined;const n2=N.get(j);assert(n2);return n2;};
 const l=to(f,'loop'),v=to(f,'vertex'),face=to(l,'face'),point=to(v,'point'),
   shell=to(face,'shell'),front=to(face,'front_shell'),surf=to(face,'surface');
 const back=[...new Set([shell,front].filter(Boolean))].map(sh=>{
   const reg=to(sh,'region');
   return [sh.type,sh.index,p(sh,'body'),reg?.type??null,reg?.index??null,reg?p(reg,'body'):null];
 });
 const body=to(v,'owner');
 const vLink=to(v,'fin'),loopFin=to(l,'fin');
 const vf=g.nodes.filter(n=>n.type===17&&n.values.vertex===v.index);
 const ff=g.nodes.filter(n=>n.type===17&&n.values.loop===l.index);
 const incoming=g.nodes.filter(n=>n.type===17&&n.values.other===f.index);
 const pointSp=S.get(point.index+':POINT.pvec');
 assert(pointSp.end-pointSp.start===24);
 assert(point.values.pvec.every((x,k)=>Object.is(x,xt.readDoubleBE(pointSp.start+k*8))));
 const list=(root,k,kind,next,previous=null)=>{
   const ids=[];let x=to(root,k),before=0;
   while(x){
     assert(x.type===kind&&!ids.includes(x.index)&&(!previous||p(x,previous)===before));
     ids.push(x.index);before=x.index;x=to(x,next);
   }
   return ids;
 };
 const ls=list(face,'loop',15,'next'),vs=list(body,'vertex',18,'next','previous'),es=list(body,'edge',16,'next','previous');
 assert(ls.includes(l.index)&&ls.every(k=>p(N.get(k),'face')===face.index));
 assert(vs.includes(v.index)&&vs.every(k=>p(N.get(k),'owner')===body.index));
 assert(es.length>0&&es.every(k=>p(N.get(k),'owner')===body.index));
 assert(f.type===17&&l.type===15&&face.type===14&&v.type===18&&point.type===29&&body.type===12);
 assert(p(v,'fin')===f.index&&p(point,'owner')===v.index&&p(l,'fin')===f.index);
 assert(p(f,'forward')===f.index&&p(f,'backward')===f.index&&p(f,'next_at_vx')===0);
 assert(vf.length===1&&vf[0].index===f.index&&ff.length===1&&ff[0].index===f.index);
 assert(incoming.length===0&&!g.nodes.some(n=>n.type===16&&n.values.fin===f.index));
 assert(back.length>=1&&back.every(([st,si,bd,rt,ri,rb])=>st===13&&rt===19&&(!bd||bd===body.index)&&rb===body.index));
 for(const [sh,which] of [[shell,'face'],[front,'front_face']])if(sh){
   const q=to(sh,'region');assert(list(q,'shell',13,'next').includes(sh.index));
   const carry=list(sh,which,14,which==='face'?'next':'next_front',which==='face'?'previous':'previous_front');
   assert(carry.includes(face.index));
 }
 const paired=[];
 for(const k of es){
   const e=N.get(k),j=to(e,'fin'),o=j?.type===17?to(j,'other'):null;
   if(o?.type!==17||o.index===j.index||p(o,'other')!==j.index||p(j,'edge')!==e.index||p(o,'edge')!==e.index)continue;
   const signs=[j,o].map(q=>req(q,'sense','c')[0]).sort().join('');
   if(signs==='+-')paired.push([e.index,j.index,o.index]);
 }
 assert(paired.length>0);
 const fields=r.map(([a,z,n,kind])=>{
    const [value,s]=req(f,n.split('.')[1],kind);assert(s.start===a&&s.end===z);
    const controls=[-4,-2,2,4].map(j=>[xt.subarray(a+j,z+j).equals(xt.subarray(a,z)),
       xt.subarray(f.start+j,f.start+j+2).equals(xt.subarray(f.start,f.start+2))&&
       xt.subarray(I.get(f.index).start+j,I.get(f.index).end+j).equals(xt.subarray(I.get(f.index).start,I.get(f.index).end))]);
    return [a,z,n,kind,value,controls];
 });
 assert(fields.length===4&&fields.every(([a,z,k,kind,value,controls])=>
   (k==='FIN.sense'?value==='?'&&z-a===1:value===0&&z-a===2)&&!controls.some(([x,y])=>x&&y)));
 return {body:body.index,bodyType:body.type,loop:[l.index,l.type],face:[face.index,face.type],
    carrier:[surf?.index,surf?.name],fin:f.index,finsAtVertex:vf.map(n=>n.index),finsInLoop:ff.map(n=>n.index),
    incoming:incoming.length,v:[v.index,v.type,vLink?.index],point:[point.index,point.type,p(point,'owner')],
    bodyHead:[p(body,'vertex'),p(body,'edge')],links:[p(f,'forward'),p(f,'backward'),p(f,'next_at_vx')],
    loopHead:loopFin?.index,faceLoop:p(face,'loop'),loopNext:p(l,'next'),shells:back,loops:ls.length,vertices:vs.length,edges:es.length,paired,fields};
}
