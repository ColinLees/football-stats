// ---- predictions for the league table tab
let wfCache=null;
function getWF(){const d=merged(),key=d.length+'|'+d.map(m=>m.result.winner[0]).join('');if(wfCache&&wfCache.key===key)return wfCache.v;wfCache={key,v:walkForward(d,{lambda:8},10)};return wfCache.v}
window.addEventListener('message',e=>{if(e.source!==frames[0].contentWindow||!e.data||e.data.type!=='ready')return;
 setTimeout(()=>frames[0].contentWindow.postMessage({type:'preds',preds:getWF()},'*'),0)});
