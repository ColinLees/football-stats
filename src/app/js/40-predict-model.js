// <predict>
const sig=x=>1/(1+Math.exp(-x));
function fitModel(d,opts){
 opts=opts||{};const lam=opts.lambda!=null?opts.lambda:4,useB=opts.useB!==false,iters=opts.iters||500,sc=opts.sc||0.5;
 const ms=d.filter(m=>!(opts.skipInferred&&m.result.inferred));
 const names=[...new Set(ms.flatMap(m=>m.whites.concat(m.colours)))].sort();
 const ix={};names.forEach((p,i)=>ix[p]=i);
 const X=ms.map(m=>({w:m.whites.map(p=>ix[p]),c:m.colours.map(p=>ix[p]),o:m.result.winner==='Draw'?'D':m.result.winner==='Whites'?'W':'L'}));
 const r=new Array(names.length).fill(0);let b=0,th=0.5;
 const cnt=new Array(names.length).fill(0);X.forEach(m=>m.w.concat(m.c).forEach(i=>cnt[i]++));
 const step=cnt.map(c=>1/(sc*c+lam)),lb=opts.lb!=null?opts.lb:4,lt=opts.lt!=null?opts.lt:20,t0=0.4,sb=1/(sc*X.length+Math.max(lb,lt));
 for(let it=0;it<iters;it++){
  const g=new Array(names.length).fill(0);let gb=0,gt=0;
  X.forEach(m=>{
   let dd=b;m.w.forEach(i=>dd+=r[i]);m.c.forEach(i=>dd-=r[i]);
   let gd,gth;
   if(m.o==='W'){const s=sig(dd-th);gd=1-s;gth=-(1-s)}
   else if(m.o==='L'){const s=sig(-dd-th);gd=-(1-s);gth=-(1-s)}
   else{const a=sig(dd+th),c=sig(dd-th),den=Math.max(a-c,1e-9);gd=(a*(1-a)-c*(1-c))/den;gth=(a*(1-a)+c*(1-c))/den}
   m.w.forEach(i=>g[i]+=gd);m.c.forEach(i=>g[i]-=gd);gb+=gd;gt+=gth;});
  for(let i=0;i<r.length;i++)r[i]+=step[i]*(g[i]-lam*r[i]);
  if(useB)b+=sb*(gb-lb*b);th=Math.max(0.05,th+sb*(gt-lt*(th-t0)));
 }
 const rating={};names.forEach((p,i)=>rating[p]=r[i]);
 return {rating,b,th,n:ms.length};
}
function predictMatch(model,whites,colours){
 let dd=model.b;whites.forEach(p=>dd+=model.rating[p]||0);colours.forEach(p=>dd-=model.rating[p]||0);
 const pw=sig(dd-model.th),pc=sig(-dd-model.th);return {w:pw,c:pc,d:Math.max(0,1-pw-pc),dd};
}
function mulberry(seed){return function(){seed|=0;seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
function bootModels(d,opts,B){const rnd=mulberry(12345),out=[];for(let k=0;k<B;k++){const s=d.map(()=>d[Math.floor(rnd()*d.length)]);out.push(fitModel(s,opts))}return out}
function backtest(d,opts,start){
 const oc=m=>m.result.winner==='Draw'?'D':m.result.winner==='Whites'?'W':'L';
 let hit=0,dec=0,hitC=0,ll=0,llb=0,n=0;
 for(let i=start;i<d.length;i++){
  const tr=d.slice(0,i),m=d[i];if(opts.skipInferred&&m.result.inferred)continue;const mod=fitModel(tr,opts),p=predictMatch(mod,m.whites,m.colours),o=oc(m),q={W:p.w,L:p.c,D:p.d};
  ll-=Math.log(Math.max(q[o],1e-6));
  const c={W:1,L:1,D:1};tr.forEach(t=>c[oc(t)]++);llb-=Math.log(c[o]/(tr.length+3));n++;
  if(o!=='D'){dec++;if((p.w>p.c)===(o==='W'))hit++;if(o==='L')hitC++}}
 return {start,n,dec,hit,hitC,ll:n?ll/n:0,base:n?llb/n:0};
}
function walkForward(d,opts,minPrior){
 return d.map((m,i)=>{if(i<minPrior)return null;const p=predictMatch(fitModel(d.slice(0,i),opts),m.whites,m.colours);return {w:p.w,d:p.d,c:p.c}});
}
// </predict>
