// ---- Team picker
const RULE_W='Tony',RULE_C='Jon C',TMAX=16;
let tp={},textra=[],fcache=null,topts=[],tshuf=false;
function getFit(){const d=merged(),key=d.length+'|'+pinf;if(fcache&&fcache.key===key)return fcache;fcache={key,model:fitModel(d,pOpts())};return fcache}
function tDraw(){
 const G=gamesBy();textra.forEach(p=>{if(!(p in G))G[p]=0});Object.keys(tp).forEach(p=>{if(!(p in G))G[p]=0});
 const names=Object.keys(G).sort((a,b)=>G[b]-G[a]||cmp(a,b)),n=Object.keys(tp).length;
 $('tplist').innerHTML=names.map(p=>'<div class="pr"><span class="n" title="'+esc(p)+'">'+esc(p)+'</span><span class="g" title="Games played">'+G[p]+'</span>'+
  '<button type="button" data-t="'+esc(p)+'" aria-pressed="'+(!!tp[p])+'"'+(!tp[p]&&n>=TMAX?' disabled':'')+'>Playing</button></div>').join('');
 $('tcount').textContent=n+' playing'+(n>TMAX-1&&n>=TMAX?' (the most this tab can handle)':'')+'.';
}
function tSuggest(){
 const out=$('tout'),names=Object.keys(tp).sort(cmp),n=names.length;
 const rule=names.includes(RULE_W)&&names.includes(RULE_C);
 $('trule').textContent=rule?RULE_W+' and '+RULE_C+' are both playing, so '+RULE_W+' is on Whites and '+RULE_C+' is on Colours in every option.':
  'The rule that '+RULE_W+' plays for Whites and '+RULE_C+' plays for Colours applies only when both are playing.';
 if(n<2){out.innerHTML='<p class="mu" style="margin:0">Choose at least 2 players.</p>';topts=[];return}
 const {model}=getFit(),r=names.map(p=>model.rating[p]||0),R=r.reduce((a,b)=>a+b,0),ex=$('tx').value;
 const sizes=n%2===0?[n/2]:ex==='W'?[(n+1)/2]:ex==='C'?[(n-1)/2]:[(n-1)/2,(n+1)/2];
 const fw=rule?names.indexOf(RULE_W):-1,fc=rule?names.indexOf(RULE_C):-1,res=[];
 for(let m=0;m<(1<<n);m++){
  let k=0,s=0;for(let i=0;i<n;i++)if(m&(1<<i)){k++;s+=r[i]}
  if(!sizes.includes(k))continue;
  if(fw>=0&&!(m&(1<<fw)))continue;if(fc>=0&&(m&(1<<fc)))continue;
  res.push({m,gap:Math.abs(model.b+2*s-R)});}
 if(!res.length){out.innerHTML='<p class="mu" style="margin:0">No valid teams.</p>';topts=[];return}
 res.sort((a,b)=>a.gap-b.gap);
 const probs=o=>{const dd=model.b+(function(){let s=0;for(let i=0;i<n;i++)s+=(o.m&(1<<i))?r[i]:0;return 2*s-R})(),pw=sig(dd-model.th),pc=sig(-dd-model.th);return {w:pw,c:pc,d:Math.max(0,1-pw-pc)}};
 let pick=res.slice(0,5);
 if(tshuf){const pool=res.filter(o=>Math.abs(probs(o).w-probs(o).c)<=0.06);const a=pool.length>=5?pool:res.slice(0,Math.min(res.length,10));
  for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}
  pick=a.slice(0,5).sort((x,y)=>x.gap-y.gap);}
 topts=pick.map(o=>{const w=[],c=[];names.forEach((p,i)=>((o.m&(1<<i))?w:c).push(p));return {w,c,p:probs(o)}});
 let h='';
 topts.forEach((o,i)=>{const W=Math.round(100*o.p.w),C=Math.round(100*o.p.c),D=100-W-C;
  h+='<div class="card"><h2>Option '+(i+1)+(i===0&&!tshuf?' <span class="mu" style="font-weight:400">(most balanced)</span>':'')+'</h2>'+
   '<div class="sum" style="margin-top:0"><div><b style="color:var(--fg)">Whites ('+o.w.length+'):</b> '+esc(o.w.join(', '))+'</div><div><b style="color:var(--fg)">Colours ('+o.c.length+'):</b> '+esc(o.c.join(', '))+'</div></div>'+
   '<div class="pbar" aria-hidden="true"><span style="flex:'+W+';background:var(--s2)"></span><span style="flex:'+D+';background:var(--mut)"></span><span style="flex:'+C+';background:var(--s3)"></span></div>'+
   '<div class="row"><span class="pleg"><span><span class="dot" style="background:var(--s2)"></span>Whites win '+W+'%</span><span><span class="dot" style="background:var(--mut)"></span>Draw '+D+'%</span><span><span class="dot" style="background:var(--s3)"></span>Colours win '+C+'%</span></span>'+
   '<button type="button" data-o="'+i+'" style="margin-left:auto">Open in predictor</button></div></div>';});
 if(n%2===1)h+='<p class="s" style="margin:0 0 6px">An odd number of players means the teams differ in size by one.</p>';
 h+='<p class="s" style="font-size:13px;margin:0">"Balanced" means the closest chances of a Whites win and a Colours win. It uses the same player ratings as the Match predictor. Those ratings did not beat a simple guess when tested on past matches, so treat the balance as a rough guide. Press Shuffle to see other near-equal options.</p>';
 out.innerHTML=h;
}
$('tplist').addEventListener('click',e=>{const b=e.target.closest('button[data-t]');if(!b||b.disabled)return;
 const p=b.dataset.t;if(tp[p])delete tp[p];else tp[p]=1;tshuf=false;tDraw();tSuggest();});
function tAdd(){const raw=$('tnp').value.replace(/\s+/g,' ').trim();if(!raw)return;
 const G=gamesBy(),hit=Object.keys(G).concat(textra).find(x=>x.toLowerCase()===raw.toLowerCase());
 if(!hit)textra.push(raw);$('tnp').value='';if(Object.keys(tp).length<TMAX)tp[hit||raw]=1;tshuf=false;tDraw();tSuggest();}
$('tnpb').addEventListener('click',tAdd);
$('tnp').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();tAdd()}});
$('tclr').addEventListener('click',()=>{tp={};textra=[];tshuf=false;tDraw();tSuggest()});
$('tx').addEventListener('change',()=>{tshuf=false;tSuggest()});
$('tshuf').addEventListener('click',()=>{tshuf=true;tSuggest()});
$('tout').addEventListener('click',e=>{const b=e.target.closest('button[data-o]');if(!b)return;
 const o=topts[+b.dataset.o];if(!o)return;pk={};o.w.forEach(p=>pk[p]='W');o.c.forEach(p=>pk[p]='C');
 const G=gamesBy();pextra=o.w.concat(o.c).filter(p=>!(p in G));pDraw();
 const i=tabs.findIndex(x=>x.dataset.pane==='p-pred');pick(i);predictRender();});
function pickerRefresh(){fcache=null;tDraw();tSuggest();}

