function inspect(xt,g){
 const N=new Map(g.nodes.map(n=>[n.index,n])),S=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const s=(n,k)=>n&&S.get(n.index+':'+n.name+'.'+k);
 const data=[],counts={};
 const add=(k)=>bump(counts,k);
 function ptr(n,k){
   const p=s(n,k);
   if(p?.kind!=='p')return null;
   const a=xt.readInt16BE(p.start), b=a<0?xt.readInt16BE(p.start+2):0;
   assert(a!==0&&(a>0||b>0)&&p.end-p.start===(a<0?4:2));
   const v=a<0?b*32767-a-1:a-1;
   assert.equal(v,n.values[k]);
   return v;
 }
 const to=(n,k)=>N.get(ptr(n,k));
 function sense(n){
   const p=s(n,'sense');
   assert(p?.kind==='c'&&p.start>=n.start&&p.end<=n.end&&p.end-p.start===1);
   const c=String.fromCharCode(xt[p.start]);assert.equal(c,n.values.sense);
   return [p.start,c];
 }
 function v(n,k){
   const p=s(n,k);assert(p?.kind==='v'&&p.end-p.start===24);
   return xt.subarray(p.start,p.end).toString('hex');
 }
 for(const n of g.nodes)if(n.type===50){
   const sn=sense(n);
   const row=[n.index,sn,null];data.push(row);
   const f=to(n,'owner');
   if(f?.type!==14||ptr(f,'surface')!==n.index){add('faceRefusal');continue;}
   const l=to(f,'loop'),sh=[to(f,'shell'),to(f,'front_shell')].filter(Boolean);
   const b=to(sh[0],'body');
   if(l?.type!==15||ptr(l,'face')!==f.index||ptr(l,'next')!==0||!sh.length||
       sh.some(a=>a.type!==13||ptr(a,'body')!==b?.index)||b?.type!==12){add('singleLoopOwnerRefusal');continue;}
   const head=to(l,'fin'),seen=new Set(),P=[];let q=head,good=true;
   while(q?.type===17&&!seen.has(q.index)&&seen.size<=4){
     seen.add(q.index);
     const next=to(q,'forward'),peer=to(q,'other'),e=to(q,'edge');
     if(e?.type!==16||ptr(e,'owner')!==b.index||peer?.type!==17||q.index===peer.index||
        ptr(peer,'other')!==q.index||ptr(peer,'edge')!==e.index||![q.index,peer.index].includes(ptr(e,'fin'))||
        ptr(q,'loop')!==l.index||next?.type!==17||ptr(next,'backward')!==q.index||
        ptr(q,'curve')!==0||ptr(peer,'curve')!==0){good=false;break;}
     const t=to(e,'curve'),u=to(q,'vertex'),p=to(u,'point');
     if(t?.type!==30||ptr(t,'owner')!==e.index||u?.type!==18||ptr(u,'owner')!==b.index||p?.type!==29||
        ptr(p,'owner')!==u.index){good=false;break;}
     P.push([q.index,u.index,p.index,peer.index,ptr(peer,'vertex'),e.index,t.index,v(p,'pvec'),v(t,'pvec'),v(t,'direction')]);
     q=next;
   }
   if(!good||q?.index!==head?.index||![3,4].includes(P.length)||new Set(P.map(x=>x[5])).size!==P.length||
     P.some((x,j)=>x[1]!==P[(j+1)%P.length][4])){add('finOrLineRefusal');continue;}
   row[2]=[f.index,sense(f),l.index,v(n,'pvec'),v(n,'normal'),P];
 }
 return {data,counts};
}
