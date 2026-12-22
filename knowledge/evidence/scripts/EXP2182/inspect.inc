const rawNode=new WeakMap();
const nativeParse=X.parse;
X.parse=(bytes,binary,...args)=>{
 const a=nativeParse(bytes,binary,...args);
 if(!a.error&&a.terminated&&a.consumed===a.total&&binary){
   const words=new Map(a.spans.filter(s=>s.node!==undefined).map(s=>[s.node+':'+s.label,s]));
   const frame=hash(bytes);
   for(const node of a.nodes)rawNode.set(node,{bytes,node,words,frame,le:a.header.littleEndian});
 }
 return a;
};
const nativeMerge=P.merge;
P.merge=(parts,...args)=>{
 const a=nativeMerge(parts,...args),src=parts.flatMap(p=>p.nodes);
 assert.equal(a.nodes.length,src.length);
 for(const [i,n] of a.nodes.entries()){
   const from=src[i];
   assert(n.type===from.type&&n.start===from.start&&n.end===from.end&&n.index>=from.index);
   const a=rawNode.get(from);assert(a);rawNode.set(n,a);
 }
 return a;
};
function spanOf(n,key,kind,width){
 const a=rawNode.get(n);assert(a);
 const s=a.words.get(a.node.index+':'+a.node.name+'.'+key);
 if(!s){assert(!Object.hasOwn(n.values,key));return null;}
 assert(s.kind===kind&&s.start>=a.node.start&&s.end<=a.node.end&&width.includes(s.end-s.start));
 return {...a,s};
}
function rawPointer(n,key){
 const a=spanOf(n,key,'p',[2,4]);
 if(!a)return null;
 const i=p=>a.le?a.bytes.readInt16LE(p):a.bytes.readInt16BE(p);
 const v=i(a.s.start),r=v>0?v-1:i(a.s.start+2)*32767-v-1;
 assert(r>=0&&r===a.node.values[key]&&(v>0)===(a.s.end-a.s.start===2));
 assert.equal(r===0?0:r+n.index-a.node.index,n.values[key]);
 return r;
}
function precision(n,key='tolerance'){
 const a=spanOf(n,key,'f',[8]);
 if(!a)return ['omitted'];
 const x=a.le?a.bytes.readDoubleLE(a.s.start):a.bytes.readDoubleBE(a.s.start);
 const w=a.le?a.bytes.readBigUInt64LE(a.s.start):a.bytes.readBigUInt64BE(a.s.start);
 const nullWord=w===0xc2bc928f996e0000n;
 assert(Object.is(nullWord?null:x,n.values[key]));
 return [nullWord?'nativeNull':!Number.isFinite(x)?'nonfinite':x>0?'positive':x===0?'zero':'negative',a.s.start,w.toString(16).padStart(16,'0')];
}
function savedTrim(f,N){
 const r=rawPointer(f,'curve');
 if(r===null)return 'omitted';
 if(!r)return 'nativeNull';
 const T=N.get(f.values.curve);
 if(!T)return 'unresolved';
 if(T.name!=='TRIMMED_CURVE')return T.name;
 const B=N.get(T.values.basis_curve);
 rawPointer(T,'basis_curve');
 if(!B||B.name!=='SP_CURVE')return 'trimmed '+(B?.name??'unresolved');
 const S=N.get(B.values.surface), F=N.get(N.get(f.values.loop)?.values.face);
 rawPointer(B,'surface');
 return S&&F?.values.surface===S.index?'own SP trim':'other SP trim';
}
function reciprocalPrecision(e,f,o,N,F,V,bd){
 const ep=rawPointer(e,'curve'), c=N.get(e.values.curve);
 const primary=ep===null?'omitted':ep===0?'nativeNull':c?.name??'unresolved';
 const curveA=savedTrim(f,N),curveB=savedTrim(o,N);
 const w=[precision(e),precision(F),precision(V),precision(bd,'res_linear')];
 const broad=primary==='nativeNull'&&curveA==='own SP trim'&&curveB==='own SP trim';
 const strict=primary!=='nativeNull'&&primary!=='unresolved'&&primary!=='omitted'&&
     curveA===curveB&&curveA==='nativeNull'&&w.slice(0,3).every(x=>x[0]==='nativeNull');
 return {primary,auxiliaries:[curveA,curveB],edgeTolerance:w[0],faceTolerance:w[1],vertexTolerance:w[2],bodyResolution:w[3],tolerantShape:broad,
         regularNoLocalPrecision:strict,frame:rawNode.get(e).frame};
}
const precisionOutput=[];
