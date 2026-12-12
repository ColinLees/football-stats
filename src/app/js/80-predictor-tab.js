// ---- Match predictor
let pk={},pextra=[],pcache=null,pinf=true;
const pOpts=()=>({lambda:8,skipInferred:!pinf});
function ensureModel(){
 const d=merged(),key=d.length+'|'+pinf;
 if(pcache&&pcache.key===key)return pcache;
 const o=pOpts(),model=fitModel(d,o);
 pcache={key,model,boots:bootModels(d,o,40),bt:backtest(d,o,14),G:gamesMap(d)};return pcache;
}
function pDraw(){
 const G=gamesBy();pextra.forEach(p=>{if(!(p in G))G[p]=0});Object.keys(pk).forEach(p=>{if(!(p in G))G[p]=0});
 const names=Object.keys(G).sort((a,b)=>G[b]-G[a]||cmp(a,b));
 $('pplist').innerHTML=names.map(p=>'<div class="pr"><span class="n" title="'+esc(p)+'">'+esc(p)+'</span><span class="g" title="Games played">'+G[p]+'</span>'+
  '<button type="button" data-q="'+esc(p)+'" data-t="W" aria-pressed="'+(pk[p]==='W')+'">Whites</button>'+
  '<button type="button" data-q="'+esc(p)+'" data-t="C" aria-pressed="'+(pk[p]==='C')+'">Colours</button></div>').join('');
 pSum();
}
const pTeam=t=>Object.keys(pk).filter(p=>pk[p]===t).sort(cmp);
function pSum(){const w=pTeam('W'),c=pTeam('C');
 $('psw').innerHTML='<b>Whites ('+w.length+'):</b> '+(esc(w.join(', '))||'none yet');
 $('psc').innerHTML='<b>Colours ('+c.length+'):</b> '+(esc(c.join(', '))||'none yet');}
function predictRender(){
 const w=pTeam('W'),c=pTeam('C'),out=$('pout');
 if(!w.length||!c.length){out.innerHTML='<p class="mu" style="margin:0">Put at least one player on each team to see a prediction.</p>';return}
 const M=ensureModel(),p=predictMatch(M.model,w,c),rg=M.boots.map(m=>predictMatch(m,w,c));
 const q=(arr,f)=>{const s=arr.slice().sort((x,y)=>x-y);return s[Math.max(0,Math.min(s.length-1,Math.round(f*(s.length-1))))]};
 const W=Math.round(100*p.w),C=Math.round(100*p.c),D=100-W-C,rr=k=>[Math.round(100*q(rg.map(x=>x[k]),.1)),Math.round(100*q(rg.map(x=>x[k]),.9))];
 const rw=rr('w'),rc=rr('c'),rd=rr('d');
 const close=Math.abs(W-C)<5,win=W>=C?'Whites':'Colours',top=Math.max(W,C),rngTop=W>=C?rw:rc,span=rngTop[1]-rngTop[0];
 const noSkill=M.bt.hit<=M.bt.hitC,cert=noSkill||span>=25?(span>=40?'Very uncertain':'Uncertain'):'Moderately certain';
 let h='<div class="card"><div class="big">'+(close?'Too close to call':esc(win)+' are more likely to win')+'</div>'+
  '<div>'+(close?'Whites '+W+'%, Colours '+C+'%':top+'% chance of a win. '+cert+'.')+' Draw '+D+'%.</div>'+
  '<div class="pbar" aria-hidden="true"><span style="flex:'+W+';background:var(--s2)"></span><span style="flex:'+D+';background:var(--mut)"></span><span style="flex:'+C+';background:var(--s3)"></span></div>'+
  '<div class="pleg"><span><span class="dot" style="background:var(--s2)"></span><b>Whites win '+W+'%</b> <span class="mu">(likely range '+rw[0]+' to '+rw[1]+'%)</span></span>'+
  '<span><span class="dot" style="background:var(--mut)"></span><b>Draw '+D+'%</b> <span class="mu">(range '+rd[0]+' to '+rd[1]+'%)</span></span>'+
  '<span><span class="dot" style="background:var(--s3)"></span><b>Colours win '+C+'%</b> <span class="mu">(likely range '+rc[0]+' to '+rc[1]+'%)</span></span></div></div>';
 const notes=[],bt=M.bt,unk=w.concat(c).filter(x=>!(M.G[x]>0)),few=w.concat(c).filter(x=>M.G[x]>0&&M.G[x]<5);
 if(w.length!==c.length)notes.push('The teams have different sizes ('+w.length+' v '+c.length+'). Only 5 past matches had uneven teams, so treat this result with extra care.');
 if(unk.length)notes.push('No history for '+unk.join(', ')+'. The model treats them as an average player.');
 if(few.length)notes.push('Fewer than 5 games: '+few.join(', ')+'.');
 if(noSkill)notes.unshift('Low confidence: on past matches this model did not beat the simple guess of always picking Colours. See the box below.');
 h+=notes.map(n=>'<p class="s" style="margin:0 0 6px">'+esc(n)+'</p>').join('');
 const rows=w.map(x=>[x,'Whites']).concat(c.map(x=>[x,'Colours'])).map(([x,t])=>({x,t,r:M.model.rating[x]||0,g:M.G[x]||0})).sort((a,b)=>b.r-a.r||cmp(a.x,b.x));
 h+='<details><summary>Player ratings used</summary><table class="st" style="margin-top:6px"><tr><th class="l">Player</th><th>Team</th><th>Games</th><th title="Positive means the team did better with this player">Rating</th></tr>'+
  rows.map(r=>'<tr><td class="l">'+esc(r.x)+'</td><td>'+r.t+'</td><td>'+r.g+'</td><td>'+(r.r>=0?'+':'')+r.r.toFixed(2)+'</td></tr>').join('')+
  '<tr><td class="l mu" colspan="3">Whites v Colours effect (Colours have won more often)</td><td>'+(M.model.b>=0?'+':'')+M.model.b.toFixed(2)+'</td></tr></table>'+
  '<p class="s" style="font-size:13px;margin:6px 0 0">A team score is the sum of its player ratings. A higher number means a better chance for that side. The ratings are small and move a lot when new matches are added.</p></details>';
 const pc=bt.dec?Math.round(100*bt.hit/bt.dec):0,pcc=bt.dec?Math.round(100*bt.hitC/bt.dec):0,cmpw=bt.hit>bt.hitC?'better than':bt.hit<bt.hitC?'worse than':'the same as';
 h+='<div class="card" style="margin-top:10px"><h2>How good is this model?</h2><p style="margin:0 0 6px">The model replayed '+bt.n+' past matches (match '+(bt.start+1)+' onward), using only the matches before each one. It picked the winner in <b>'+bt.hit+' of '+bt.dec+'</b> decisive matches ('+pc+'%). Always picking Colours would have been right '+bt.hitC+' times ('+pcc+'%), so the model is '+cmpw+' that simple guess.</p>'+
  '<p class="s" style="margin:0;font-size:13px">With so few matches, any result here can change by chance. The likely ranges come from 40 re-runs on resampled matches.</p></div>';
 out.innerHTML=h;
}
$('pplist').addEventListener('click',e=>{const b=e.target.closest('button[data-q]');if(!b)return;
 const x=b.dataset.q,t=b.dataset.t;if(pk[x]===t)delete pk[x];else pk[x]=t;
 b.closest('.pr').querySelectorAll('button').forEach(y=>y.setAttribute('aria-pressed',pk[x]===y.dataset.t));pSum();predictRender();});
function pAddPlayer(){const raw=$('pnp').value.replace(/\s+/g,' ').trim();if(!raw)return;
 const G=gamesBy(),hit=Object.keys(G).concat(pextra).find(x=>x.toLowerCase()===raw.toLowerCase());
 if(hit){$('pnp').value='';return}pextra.push(raw);$('pnp').value='';pDraw();}
$('pnpb').addEventListener('click',pAddPlayer);
$('pnp').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();pAddPlayer()}});
$('pclr').addEventListener('click',()=>{pk={};pextra=[];pDraw();predictRender()});
$('pinf').addEventListener('change',()=>{pinf=$('pinf').checked;pcache=null;predictRender()});
function predictRefresh(){pcache=null;pDraw();if(!$('p-pred').hidden)predictRender();else $('pout').innerHTML='<p class="mu" style="margin:0">Put at least one player on each team to see a prediction.</p>'}

