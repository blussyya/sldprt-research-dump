'use strict';
const fs=require('node:fs'),vm=require('node:vm'),{createRequire}=require('node:module');
const path=require.resolve('../EXP685/native_vertex_incidence.cjs');
let source=fs.readFileSync(path,'utf8');
const set=(before,after)=>{
 if(source.split(before).length!==2)throw Error('missing '+before);
 source=source.replace(before,after);
};
set('const W=new Map()', 'const stars=[];const W=new Map()');
set('const exactBody=k=>N.get(k)?.values.body??null;',String.raw`
     const exactBody=k=>N.get(k)?.values.body??null;
     for(const vertex of sameExact){
      const [id,number,owner]=vertex;
      const F=nodes.filter(x=>x.type===14&&
        (exactBody(x.values.shell)||exactBody(x.values.front_shell))===owner);
      const allV=V.filter(x=>x[2]===owner).map(x=>x[3]);
      const minimum=[0,1,2].map(j=>Math.min(...allV.map(x=>x[j])));
      const maximum=[0,1,2].map(j=>Math.max(...allV.map(x=>x[j])));
      const here=vertex[3].map((x,i)=>Math.abs(x-minimum[i])<=T?-1:Math.abs(x-maximum[i])<=T?1:0);
      const fids=[],supports=compatible.filter(x=>x[3]===owner).map(x=>x[2]);
      for(const f of F){
       let incident=false;const vertices=new Set();
       const loops=new Set();
       for(let l=f.values.loop;l;l=N.get(l).values.next){
        if(loops.has(l))throw Error('repeated face loop');
        loops.add(l);
        const head=N.get(l).values.fin;
        if(!head)continue;
        let fin=head;const fins=new Set();
        do{
         if(fins.has(fin))throw Error('repeated fin before returning to the start');
         fins.add(fin);
         const k=N.get(fin).values;
         if(k.vertex===id)incident=true;
         if(k.vertex)vertices.add(k.vertex);
         fin=k.forward;
        }while(fin!==head);
       }
       if(incident){
        const s=N.get(f.values.surface);
        const normal=s?.values.normal,origin=s?.values.pvec;
        let label=null;
        if(s?.type===50&&normal&&origin){
         const axes=normal.flatMap((v,k)=>Math.abs(Math.abs(v)-1)<=1e-12?[k]:[]);
         if(axes.length===1){
          const j=axes[0];
          if(Math.abs(origin[j]-minimum[j])<=T)label='XYZ'[j]+'-';
          else if(Math.abs(origin[j]-maximum[j])<=T)label='XYZ'[j]+'+';
         }
        }
        const pts=[...vertices].map(k=>N.get(N.get(k).values.point).values.pvec);
        fids.push([f.values.node_id,s?.type??null,label,supports.includes(f.values.node_id),pts,s?.values.pvec]);
       }
      }
      stars.push([d,i,c,at,phase,stage,owner,id,number,here,F.length,fids.sort((a,b)=>a[0]-b[0])]);
     }
`);
set('{counts,rows:out.sort()}', '{counts,stars:stars.sort()}');
vm.compileFunction(source,['require'])(createRequire(path));
