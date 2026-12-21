from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
k=' const allB=g.nodes.filter'
assert s.count(k)==1
s=s.replace(k,''' const ids=g.spans.filter(r=>r.label==='node_index');
 const I=new Map(g.nodes.map((n,i)=>[n.index,ids[i]]));
 const metadata=[];
 assert(ids.length===g.nodes.length&&!g.header.littleEndian);
'''+k)
k='   associations.push([n.index'
assert s.count(k)==1
s=s.replace(k,'''   const controls={trials:0,isolated:0,compound:0};
   for(const [j,o,name] of [[1,a,'curve_form'],[2,b,'self_int']]){
       const [p0,v]=codes[j],slot=span(o,name),index=I.get(o.index);
       const d=g.edits.find(z=>z.type===o.type)?.fields.find(z=>z.name===name);
       const expected=j===1?136:135;
       function yes(shift){
          const q=ptr(index.start+shift),loc=o.start+shift;
          return loc>=0&&loc+2<=xt.length&&xt.readInt16BE(loc)===expected&&q?.[0]===o.index&&q[1]===index.end-index.start;
       }
       assert(o.type===expected&&yes(0)&&d?.kind==='u'&&d.count===1&&d.transmit!==false);
       assert(p0===slot.start&&slot.value===v&&slot.start>=o.start&&slot.end<=o.end&&xt.readUInt8(p0)===v);
       for(const t of [-4,-2,2,4]){
          controls.trials++;
          if(xt[p0+t]===v){controls.isolated++;if(yes(t))controls.compound++;}
       }
   }
   const a0=cv.node.end-cv.node.length*8;
   function polygon(rev){
       if(![2,3].includes(dm-Number(Boolean(rational)))||!cv.value.every(Number.isFinite))return 'unsupported';
       function row(i){
          const r=Array.from({length:dm},(_,j)=>dyadic(xt.readBigUInt64BE(a0+8*(i*dm+j))));
          if(!rational)r.push([1n,0]);
          if(r.at(-1)[0]<=0n)return null;
          const exp=Math.min(...r.filter(x=>x[0]).map(x=>x[1]));
          return r.map(([n,e])=>n?n<<BigInt(e-exp):0n);
       }
       if(rational&&!Array.from({length:nv},(_,i)=>cv.value[i*dm+dm-1]).every(x=>x>0))return 'unsupported';
       const origin=row(rev?nv-1:0);
       let d=null;
       for(let j=1;j<nv;j++){
          const p=row(rev?nv-1-j:j);
          const r=p.slice(0,-1).map((x,k)=>x*origin.at(-1)-origin[k]*p.at(-1));
          if(!r.some(Boolean))continue;
          if(!d){d=r;continue;}
          const at=d.findIndex(Boolean);
          if(d.some((v,i)=>v*r[at]!==d[at]*r[i]))return 'noncollinear';
       }
       return d?'line':'point';
   }
   const affine=polygon(false);
   assert(affine===polygon(true));
   metadata.push([n.index,a.index,b.index,codes[1],codes[2],affine,controls]);
'''+k)
print(s.replace('return {counts,roles:', 'return {metadata,counts,roles:'))
