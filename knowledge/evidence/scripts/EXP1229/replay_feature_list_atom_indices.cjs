'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,proof]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(reader+'/src/parasolid/partition');
const base=path.resolve(__dirname,'../EXP079');
const {Reader,READ}=require(base+'/archive.js');require(base+'/config0.js');
const ledger=new Map(JSON.parse(zlib.gunzipSync(fs.readFileSync(path.resolve(__dirname,'../EXP179/ranges.json.gz')))).map(([h,i,r])=>[h+':'+i,r.filter(q=>q[2]==='atom')]));
const atom=READ.moAtom_c,node0=READ.moNodeName_c;
READ.moNodeName_c=(r,o)=>{if(r.countedAtom){o.label=r.str();return;}return node0(r,o);};
READ.moAtom_c=(r,o)=>{
 if(!r.followAtom)return atom(r,o);
 r.countedAtom=true;try{o.node=r.object('counted atom label');}finally{r.countedAtom=false;}
 if(o.node&&o.node.class!=='moNodeName_c')throw Error('bad atom name');
 if([r.u32(),r.u32(),r.i32(),r.u32()].join()!=='1,1073741824,-1,0'||r.str()!==''||r.u32()!==0)throw Error('bad atom prefix');
 const v=Array.from({length:15},()=>r.u32());
 if(v[0]||v[1]||v[6]||v[7]||v[10]!==0xffffffff||![3,6].includes(v[14]))throw Error('bad atom markers');
 o.atomId=v[2];o.kind=v[14];
};
const K=new Map(),seen=new Set(),rows=[],counts={},top={};
const count=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};
const decl=n=>Buffer.concat([Buffer.from([255,255,1,0,n.length,0]),Buffer.from(n)]);
function witness(b,n){
 const D=decl(n),p=b.indexOf(D);
 if(p<0||p+D.length+2>b.length)return null;
 const t=b.readUInt16LE(p+D.length);return t>0x8000&&t<0xffff?t&0x7fff:null;
}
for(const q of JSON.parse(fs.readFileSync(proof,'utf8')).rows){
 if(!K.has(q.file))K.set(q.file,new Map());
 if(!K.get(q.file).has(q.stream))K.get(q.file).set(q.stream,[]);
 K.get(q.file).get(q.stream).push(q);
}
function probe(B,node,comp,c,expect,legacy){
 const R=new Reader(B,node-2,{});R.legacy=legacy;R.saveCode=c;
 let solved=true;
 try{R.object('part');}catch{solved=false;}
 const witness=R.classes.get(node)?.name==='moNodeName_c'&&R.classes.get(comp)?.name==='moUnitComponent_c';
 return {R,witness,exact:solved&&R.p===B.length&&R.next===expect,legacy};
}
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,f)),h=createHash('sha256').update(raw).digest('hex'),Q0=K.get(h);
 if(!Q0||seen.has(h))continue;seen.add(h);
 const M=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz')))),S=P.streams(raw);
 for(const [i,Q]of Q0){
  const meta=M.streams.find(s=>s.id===i),N=meta.name,cn=N.replace(/-ResolvedFeatures$/,'');
  const Bb=S[cn],b=Buffer.from(S[N]),expect=b.readUInt32LE(0);
  const c=Q[0].code, checkedBase=expect>0&&expect<0x7fff&&b.readUInt16LE(2)===0;
  const n=witness(b,'moCommentsFolder_c'),v=witness(b,'moCompFeature_c');
  const R0=Bb&&n!==null&&v!==null&&n>=3&&n<=18
    ?[probe(Buffer.from(Bb),n,v,c,expect,false),probe(Buffer.from(Bb),n,v,c,expect,true)]:[];
  const X=R0.filter(r=>r.witness),exact=X.filter(r=>r.exact);
  count('scopes');count('anchoredScopes',+Boolean(X.length));count('exactScopes',+Boolean(exact.length));
  for(const q of Q){
   const Y=exact.length?exact:X;
   const r=[];
   const s=M.streams.find(s=>s.name===cn);
   const atoms=s?ledger.get(h.slice(0,8)+':'+s.id)??[]:[];
   for(const variant of Y){
    const R=variant.R;
    if(c!==15000||atoms.length<=1)continue;
    const first=[...R.objects.values()].find(o=>o.class==='moAtom_c'&&o.at===atoms[0][0]);
    if(!first||R.next!==first.index+1)continue;
    R.p=first.at;R.next=first.index-1;R.objects.delete(first.index);R.classes.delete(first.index-1);R.followAtom=true;
    for(const [a,z,,id]of atoms){
     if(R.p!==a||R.next>=expect)break;
     try{const q=R.object('next counted atom');if(q?.class!=='moAtom_c'||q.at!==a||q.end!==z||q.atomId!==id)throw Error('atom ledger mismatch');}
     catch(e){count('failedContinuation');break;}
    }
    R.followAtom=false;
   }
   for(const L of q.lists)for(const [flag,k]of L){
    count('tokens');count('legacyHeaderNotCompared',+!checkedBase);
    count('belowResolvedFeaturesStart',+(checkedBase&&k<expect));
    count('atOrAboveResolvedFeaturesStart',+(checkedBase&&k>=expect));
    const D=Y.map(({R,exact,legacy})=>{
      const o=R.objects.get(k),cl=R.classes.get(k);
      return [exact,legacy,o?.end?o.class:null,o?.end?o.at:null,cl?.name??null,R.next,
        o?.end ? atoms.find(([a,z])=>a===o.at&&z===o.end)?.[3]??null:null];
    });
    const named=new Set(D.map(x=>x[2]).filter(Boolean)),classes=new Set(D.map(x=>x[4]).filter(Boolean));
    count('completeObject',+Boolean(named.size));count('classSlot',+Boolean(classes.size));
    count('ambiguouslyDecoded',+(named.size+classes.size>1));
    for(const n of named)top[n]=(top[n]??0)+1;
    r.push([k,flag,D]);
   }
   rows.push([h.slice(0,8),i,c,q.at,q.owner,checkedBase?expect:null,r]);
  }
 }
}
if(seen.size!==K.size)throw Error('missing named fixture');
console.log(JSON.stringify({counts,objectClasses:top,rows}));
