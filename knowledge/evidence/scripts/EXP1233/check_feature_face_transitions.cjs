'use strict';
const fs=require('node:fs'),path=require('node:path'),zip=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,proof]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const W=new Map(),seen=new Set(),rows=[],counts={};
const count=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};
for(const q of JSON.parse(fs.readFileSync(proof,'utf8')).rows){
 const h=q.file.slice(0,8);
 if(!W.has(h))W.set(h,new Map());
 const m=W.get(h);if(!m.has(q.stream))m.set(q.stream,[]);
 m.get(q.stream).push({file:h,stream:q.stream,code:q.code,at:q.at,feature:q.owner,kind:q.kind,atoms:q.bodyWords.slice(0,2),third:q.bodyWords[2],listWidths:q.lists.map(x=>x.length)});
}
function attributes(nodes,keys) {
 const N=new Map(nodes.map(n=>[n.index,n])),owners=new Map(),result=new Map(),faceOwners=new Map();
 for(const a of nodes) {
  if(a.type!==81)continue;
  const o=N.get(a.values.owner),f=N.get(a.values.definition),s=N.get(f?.values.identifier)?.values.string;
  if(o?.type===14&&s==='FACE_ID_2001'){
   const body=N.get(o.values.shell)?.values.body??N.get(o.values.front_shell)?.values.body;
   const raw=N.get(a.values.fields[2])?.values.values;
   if(body&&raw?.length>=4){
    if(!faceOwners.has(body))faceOwners.set(body,new Map());
    const by=faceOwners.get(body);
    if(!by.has(raw[1]))by.set(raw[1],new Set());
    by.get(raw[1]).add(o.values.section_node_id??o.values.node_id??o.index);
   }
  }
  if(o?.type!==12||s!=='ATOM_ID_2001'&&s!=='LAST_BODY_MODIFYING_FEATURE_ID')continue;
  const w=a.values.fields.flatMap(x=>{const v=N.get(x);return v?.type===82?Array.from(v.values.values):[];});
  if(w.length!==1)continue;
  if(s==='LAST_BODY_MODIFYING_FEATURE_ID'){owners.set(o.index,w[0]);continue;}

  if(!result.has(w[0]))result.set(w[0],[]);
  result.get(w[0]).push([o.index,o.type,o.values.node_id??null,o.values.body_type??null]);
 }
 return new Map([...result.entries()].map(([k,v])=>[k,v.map(r=>[...r,owners.get(r[0])??null,faceOwners.get(r[0])??new Map()])]));
}
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,file)),h=createHash('sha256').update(raw).digest('hex'), d=h.slice(0,8),Q=W.get(d);
 if(!Q||seen.has(d))continue;seen.add(d);
 const M=JSON.parse(zip.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz')))),S=P.streams(raw);
 for(const [i,R]of Q){
  const name=M.streams.find(q=>q.id===i).name.replace(/-ResolvedFeatures$/,'-Partition'),B=S[name]??(name.endsWith('Config-0-Partition')&&M.streams.filter(v=>v.type==='Config-N-ResolvedFeatures').length===1?S.Partition:null),
        want=new Set(R.flatMap(q=>q.atoms.flatMap(a=>[a-1,a,a+1]).concat(q.third))),states=[];
  if(B){
   const S0=P.sections(B,0).out;
   for(const [j,p]of S0.entries()){
    if(p.kind!=='partition')continue;
    const b=Buffer.from(p.body),o=XT.parse(b,true);if(o.error)continue;
    states.push([j,null,attributes(o.nodes,want)]);
    if(S0[j+1]?.kind!=='deltas')continue;
    const tmp=[];
    const q=delta(Buffer.from(S0[j+1].body),{bytes:b,parsed:o},XT,(g,V)=>{if(g.header[4]===0)tmp.push([j,g.id,attributes([...V.values()],want)]);});
    if(!q.error&&!Object.keys(q.mismatch??{}).length)states.push(...tmp);
   }
  }
  for(const r of R){
   function summary(B){
    const own=[],bodies=new Map();
    for(const [atom,group]of B)for(const [body,type,node,kind,modifier,faces]of group){
     if(bodies.has(body)){bodies.set(body,null);continue;}
     bodies.set(body,atom);
     const ids=faces.get(r.feature);
     if(ids?.size)own.push([body,atom,[...ids].sort((a,b)=>a-b)]);
    }
    return {own,bodies};
   }
   const V=states.map(([j,g,a])=>[j,g,summary(a)]);
   const transitions=[];
   for(let i=0;i+1<V.length;i++){
    const [p,g,A]=V[i], [p0,g0,B]=V[i+1];
    if(p!==p0||A.own.length!==1||B.own.length||g0===null)continue;
    const [body,result,faces]=A.own[0];
    const prior=B.bodies.get(body)??null;
    if(A.bodies.get(body)!==result||prior===null||result===prior)continue;
    const afterThird=[...A.bodies.entries()].filter(x=>x[1]===r.third).map(x=>x[0]);
    const beforeThird=[...B.bodies.entries()].filter(x=>x[1]===r.third).map(x=>x[0]);
    transitions.push([p,g,g0,body,result,prior,faces,afterThird,beforeThird]);
   }
   count('records');count('recordsWithNative',+Boolean(states.length));
   count('uniqueFeatureFaceTransition',+(transitions.length===1));
   count('multipleTransitions',+(transitions.length>1));
   const t=transitions.length===1?transitions[0]:null;
   const same=t!==null&&t[4]===r.atoms[0]&&t[5]===r.atoms[1];
   count('firstMatches',+(t!==null&&t[4]===r.atoms[0]));
   count('secondMatches',+(t!==null&&t[5]===r.atoms[1]));
   count('bothMatch',+same);
   count('swappedMatches',+(t!==null&&t[5]===r.atoms[0]&&t[4]===r.atoms[1]));
   if(same&&r.atoms[1]!==r.third){
    count('distinctThirdVerifiedTransition');
    count('distinctThirdInLaterState',+Boolean(t[7].length));
    count('distinctThirdInEarlierState',+Boolean(t[8].length));
    count('distinctThirdEarlierOnly',+Boolean(t[8].length&&!t[7].length));
    count('distinctThirdDisappearsOtherSlot',+Boolean(t[8].some(i=>i!==t[3]&&!t[7].includes(i))));
   }
   count('firstOffByOne',+(t!==null&&Math.abs(t[4]-r.atoms[0])===1));
   count('secondOffByOne',+(t!==null&&Math.abs(t[5]-r.atoms[1])===1));
   rows.push({...r,nativeStates:states.length,transitions,same});
  }

 }
}
if(seen.size!==W.size)throw Error('missing fixture');
console.log(JSON.stringify({counts,rows:rows.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.at-b.at)}));
