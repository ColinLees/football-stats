// ---- add form
const sel={};  // name -> 'W' | 'C'
const $=id=>document.getElementById(id);
const fmtD=s=>new Date(s+'T00:00:00').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'});
function gamesBy(){const G={};merged().forEach(m=>m.whites.concat(m.colours).forEach(p=>G[p]=(G[p]||0)+1));return G}
let extra=[]; // new players typed in this session, not yet in any match
function drawPlayers(){
 const G=gamesBy();extra.forEach(p=>{if(!(p in G))G[p]=0});
 Object.keys(sel).forEach(p=>{if(!(p in G))G[p]=0});
 const names=Object.keys(G).sort((a,b)=>G[b]-G[a]||cmp(a,b));
 $('plist').innerHTML=names.map(p=>'<div class="pr"><span class="n" title="'+p+'">'+p+'</span><span class="g" title="Games played">'+G[p]+'</span>'+
  '<button type="button" data-p="'+p.replace(/"/g,'&quot;')+'" data-s="W" aria-pressed="'+(sel[p]==='W')+'">Whites</button>'+
  '<button type="button" data-p="'+p.replace(/"/g,'&quot;')+'" data-s="C" aria-pressed="'+(sel[p]==='C')+'">Colours</button></div>').join('');
 drawSum();
}
function drawSum(){
 const w=Object.keys(sel).filter(p=>sel[p]==='W').sort(cmp),c=Object.keys(sel).filter(p=>sel[p]==='C').sort(cmp);
 $('sw').innerHTML='<b>Whites ('+w.length+'):</b> '+(w.join(', ')||'none yet');
 $('sc').innerHTML='<b>Colours ('+c.length+'):</b> '+(c.join(', ')||'none yet');
}
$('plist').addEventListener('click',e=>{const b=e.target.closest('button[data-p]');if(!b)return;
 const p=b.dataset.p,s=b.dataset.s;if(sel[p]===s)delete sel[p];else sel[p]=s;
 b.closest('.pr').querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',sel[p]===x.dataset.s));drawSum();});
function addPlayer(){
 const raw=$('np').value.replace(/\s+/g,' ').trim();if(!raw)return;
 const G=gamesBy(),hit=Object.keys(G).concat(extra).find(p=>p.toLowerCase()===raw.toLowerCase());
 if(hit){say('"'+hit+'" is already in the list.','err');$('np').value='';return}
 extra.push(raw);$('np').value='';say('','');drawPlayers();}
$('npb').addEventListener('click',addPlayer);
$('np').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();addPlayer()}});
function say(t,k){const m=$('msg');m.textContent=t;m.className=k||''}

function nextDate(){const l=BASE.concat(added).map(m=>m.match_date).sort(cmp).pop();
 if(META.locked&&l.slice(0,4)<=String(META.season)){ // locked season: the next match starts the next year, on its first Tuesday
  const j=new Date((META.season+1)+'-01-01T00:00:00Z');j.setUTCDate(j.getUTCDate()+(2-j.getUTCDay()+7)%7);return j.toISOString().slice(0,10)}
 const d=new Date(l+'T00:00:00Z');d.setUTCDate(d.getUTCDate()+7);return d.toISOString().slice(0,10)}
function drawAdded(){
 $('added').innerHTML=added.length?added.map((m,i)=>{const r=m.result,sc=r.whites_score!=null?' '+r.whites_score+'-'+r.colours_score:'';
  return '<div class="am"><span class="t"><b>'+fmtD(m.match_date)+'</b>'+(inSeason(m)?'':' <span class="mu">('+m.match_date.slice(0,4)+' season)</span>')+': '+(r.winner==='Draw'?'Draw':r.winner+' won')+sc+
  ' <span class="mu">('+m.whites.length+' v '+m.colours.length+')</span></span><button type="button" data-del="'+i+'">Remove</button></div>'}).join(''):
  '<p class="mu" style="margin:0">No matches added yet.</p>';
 $('exp').disabled=false;$('clr').disabled=!added.length;
}
$('added').addEventListener('click',e=>{const b=e.target.closest('[data-del]');if(!b)return;
 added.splice(+b.dataset.del,1);save();drawAdded();refreshPages();drawPlayers();say('Match removed.','ok');});
$('clr').addEventListener('click',()=>{added=[];save();drawAdded();refreshPages();drawPlayers();say('All added matches removed.','ok')});
$('exp').addEventListener('click',()=>{
 const out={schema_version:META.schema_version,season:META.season,matches:merged().map(m=>{const r=Object.assign({},m.result);delete r.inferred;return Object.assign({},m,{result:r})})};
 const blob=new Blob([JSON.stringify(out,null,4)+'\n'],{type:'application/json'}),a=document.createElement('a');
 a.href=URL.createObjectURL(blob);a.download='matches-'+META.season+'.json';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),1000);});

