// ---- Local server (tools/serve_local.py): save to the project
(function(){
 const sm=sessionStorage.getItem('tfMsg');if(sm){sessionStorage.removeItem('tfMsg');setTimeout(()=>say(sm,'ok'),0)}
 if(!/^(127\.0\.0\.1|localhost)$/.test(location.hostname)||location.protocol!=='http:')return;
 fetch('/api/status').then(r=>r.json()).then(st=>{if(!st.ok)return;
  $('srv').hidden=false;$('srvnote').hidden=false;if(!st.can_publish){$('sp').disabled=true;$('sp').title='This project has no GitHub remote.'}
 }).catch(()=>{});
 function go(pub){
  if(!added.length)return say('Add a match first. There is nothing to save.','err');
  const dates=added.map(m=>fmtD(m.match_date)).join(', ');
  if(!confirm((pub?'Save and push to GitHub: ':'Save to the project: ')+added.length+' match(es) on '+dates+'.'+(pub?'\n\nThis updates the public site.':'')))return;
  const out=merged().map(m=>{const r=Object.assign({},m.result);delete r.inferred;return Object.assign({},m,{result:r})});
  $('sv').disabled=$('sp').disabled=true;say('Saving...','');
  fetch('/api/save',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({matches:out,publish:pub})})
   .then(r=>r.json()).then(res=>{
    if(res.ok){added=[];save();sessionStorage.setItem('tfMsg',res.message+(res.details?' '+res.details.join(' '):''));location.reload()}
    else{say(res.message+(res.details&&res.details.length?' '+res.details.join(' '):''),'err');$('sv').disabled=$('sp').disabled=false}})
   .catch(()=>{say('The local server did not answer. Is tools/serve_local.py still running?','err');$('sv').disabled=$('sp').disabled=false});
 }
 $('sv').addEventListener('click',()=>go(false));$('sp').addEventListener('click',()=>go(true));
})();

$('mf').addEventListener('submit',e=>{
 e.preventDefault();
 const date=$('md').value,w=Object.keys(sel).filter(p=>sel[p]==='W').sort(cmp),c=Object.keys(sel).filter(p=>sel[p]==='C').sort(cmp);
 const win=(document.querySelector('input[name=win]:checked')||{}).value;
 const ws=$('ws').value.trim(),cs=$('cs').value.trim();
 const last=BASE[BASE.length-1].match_date;
 if(!date)return say('Choose the match date.','err');
 if(date<=last)return say('The date must be after the last match on file ('+fmtD(last)+').','err');
 if(merged().some(m=>m.match_date===date))return say('A match on '+fmtD(date)+' is already added.','err');
 if(!w.length||!c.length)return say('Put at least one player on each team.','err');
 if(!win)return say('Choose the winner, or Draw.','err');
 let wsn=null,csn=null;
 if(ws||cs){
  if(!ws||!cs)return say('Enter both scores, or leave both empty.','err');
  if(!/^\d+$/.test(ws)||!/^\d+$/.test(cs))return say('Scores must be whole numbers.','err');
  wsn=+ws;csn=+cs;
  if(win==='Draw'&&wsn!==csn)return say('A draw needs equal scores.','err');
  if(win==='Whites'&&wsn<=csn)return say('Whites won, so the Whites score must be higher.','err');
  if(win==='Colours'&&csn<=wsn)return say('Colours won, so the Colours score must be higher.','err');
 }
 added.push({team_sheet_date:date,match_date:date,whites:w,colours:c,
  result:{winner:win,whites_score:wsn,colours_score:csn,raw_text:null,source:'manual',inferred:false},notes:$('nt').value.trim()||'Added in the app.'});
 save();
 Object.keys(sel).forEach(k=>delete sel[k]);extra=[];
 $('ws').value='';$('cs').value='';$('nt').value='';document.querySelectorAll('input[name=win]').forEach(r=>r.checked=false);
 $('md').value=nextDate();
 drawPlayers();drawAdded();refreshPages();
 const newP=w.concat(c).filter(p=>PLAYERS.indexOf(p)<0);
 say('Match added for '+fmtD(date)+'.'+(newP.length?' New player not in data/players.json: '+newP.join(', ')+'. Run tools/add_player.py before you save the export.':'')+(canSave?'':' Your browser did not save it, so it will be lost when you close this page. Use Export.'),canSave?'ok':'err');
});

