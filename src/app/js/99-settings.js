// ---- Settings and themes
const THEMES={
 pitch:{n:'Pitch green',light:{h:'15,110,86',bg:'#fafaf8',card:'#ffffff',bd:'#dcdcd6',fg:'#1d1d1b',mut:'#6b6b66'},dark:{h:'80,200,160',bg:'#161615',card:'#1f1f1d',bd:'#35352f',fg:'#ecece8',mut:'#9a9a93'}},
 ocean:{n:'Ocean blue',light:{h:'28,98,168',bg:'#f6f9fc',card:'#ffffff',bd:'#d5dfea',fg:'#17202b',mut:'#5f6e7e'},dark:{h:'70,140,215',bg:'#0f1620',card:'#17212d',bd:'#2a3a4c',fg:'#e6edf5',mut:'#93a3b5'}},
 sunset:{n:'Sunset orange',light:{h:'190,90,22',bg:'#fcf8f4',card:'#ffffff',bd:'#e8dccf',fg:'#251a12',mut:'#7a6a5c'},dark:{h:'215,120,50',bg:'#1a1410',card:'#241c16',bd:'#43352a',fg:'#f4ebe3',mut:'#b0a092'}},
 berry:{n:'Berry purple',light:{h:'140,55,130',bg:'#fbf7fb',card:'#ffffff',bd:'#e6d8e6',fg:'#26172a',mut:'#76637a'},dark:{h:'170,95,165',bg:'#181019',card:'#221829',bd:'#3d2c40',fg:'#f3e8f4',mut:'#b09bb3'}},
 rose:{n:'Rose red',light:{h:'190,50,85',bg:'#fdf7f8',card:'#ffffff',bd:'#ecd9dd',fg:'#2a1519',mut:'#7d6268'},dark:{h:'215,85,120',bg:'#1a1114',card:'#251a1e',bd:'#432d34',fg:'#f6e9ec',mut:'#b39ba1'}},
 slate:{n:'Slate grey',light:{h:'62,80,100',bg:'#f6f7f8',card:'#ffffff',bd:'#d9dde2',fg:'#1b1f24',mut:'#646c75'},dark:{h:'105,130,160',bg:'#14171a',card:'#1c2024',bd:'#31373d',fg:'#e8ebee',mut:'#9aa3ac'}},
 contrast:{n:'High contrast',light:{h:'0,0,0',bg:'#ffffff',card:'#ffffff',bd:'#555555',fg:'#000000',mut:'#333333'},dark:{h:'70,130,240',bg:'#000000',card:'#000000',bd:'#aaaaaa',fg:'#ffffff',mut:'#dddddd'}}
};
const CHART={
 std:{light:{up:'#1b7f5c',dn:'#c0504d',s:['#1b7f5c','#c0504d','#3b6fb6','#c98a1b','#8a5fb4','#1f9bb0','#b5547a','#5c6b73']},
      dark:{up:'#3fb88f',dn:'#e07a77',s:['#3fb88f','#e07a77','#6f9fe0','#e0b04a','#b393dc','#52c5d8','#e08bb0','#a3b0b8']}},
 cb:{light:{up:'#0072B2',dn:'#D55E00',s:['#0072B2','#D55E00','#009E73','#E69F00','#CC79A7','#56B4E9','#882255','#555555']},
     dark:{up:'#56B4E9',dn:'#E69F00',s:['#56B4E9','#E69F00','#4CC3A0','#F0A8C8','#B8A2F0','#7FD3F7','#E8837C','#BBBBBB']}}
};
const SKEY='tuesdayFootballSettings',DEF={mode:'system',theme:'pitch',chart:'std'};
let sset=Object.assign({},DEF);
try{Object.assign(sset,JSON.parse(store.getItem(SKEY)||'{}'))}catch(e){}
if(!THEMES[sset.theme])sset.theme=DEF.theme;if(!CHART[sset.chart])sset.chart=DEF.chart;if(!['system','light','dark'].includes(sset.mode))sset.mode=DEF.mode;
const mq=window.matchMedia('(prefers-color-scheme: dark)');
const curMode=()=>sset.mode==='system'?(mq.matches?'dark':'light'):sset.mode;
const rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)).join(',');
function themeVars(){
 const m=curMode(),v=THEMES[sset.theme][m],c=CHART[sset.chart][m],o={
  '--bg':v.bg,'--card':v.card,'--bd':v.bd,'--fg':v.fg,'--mut':v.mut,'--h':v.h,'--up':c.up,'--dn':c.dn,'--bar':c.up,'--w':c.up,'--l':c.dn,
  '--upc':rgb(c.up),'--dnc':rgb(c.dn),'--onacc':m==='dark'?'#111111':'#ffffff','--pw':c.s[2],'--pc':c.s[3]};
 c.s.forEach((x,i)=>o['--s'+i]=x);return o;
}
function applyTo(root){const o=themeVars();Object.keys(o).forEach(k=>root.style.setProperty(k,o[k]));root.style.colorScheme=curMode();}
function applyTheme(){
 applyTo(document.documentElement);
 frames.forEach(f=>{try{const r=f.contentDocument&&f.contentDocument.documentElement;if(r)applyTo(r)}catch(e){}});
 drawThemes();
 document.querySelectorAll('input[name=smode]').forEach(r=>r.checked=r.value===sset.mode);
 document.querySelectorAll('input[name=schart]').forEach(r=>r.checked=r.value===sset.chart);
}
function saveSettings(){try{store.setItem(SKEY,JSON.stringify(sset))}catch(e){}}
function drawThemes(){const m=curMode();
 $('tg').innerHTML=Object.keys(THEMES).map(k=>{const v=THEMES[k][m];
  return '<label class="tc"><input type="radio" name="sth" value="'+k+'"'+(k===sset.theme?' checked':'')+'><span class="sw" aria-hidden="true"><i style="background:'+v.bg+'"></i><i style="background:'+v.card+'"></i><i style="background:rgb('+v.h+')"></i><i style="background:'+v.fg+'"></i></span><b>'+THEMES[k].n+'</b></label>'}).join('');
}
$('tg').addEventListener('change',e=>{if(e.target.name==='sth'){sset.theme=e.target.value;saveSettings();applyTheme()}});
document.querySelectorAll('input[name=smode]').forEach(r=>r.addEventListener('change',()=>{sset.mode=r.value;saveSettings();applyTheme()}));
document.querySelectorAll('input[name=schart]').forEach(r=>r.addEventListener('change',()=>{sset.chart=r.value;saveSettings();applyTheme()}));
$('sreset').addEventListener('click',()=>{sset=Object.assign({},DEF);saveSettings();applyTheme()});
mq.addEventListener('change',()=>{if(sset.mode==='system')applyTheme()});
frames.forEach(f=>f.addEventListener('load',()=>{try{const r=f.contentDocument.documentElement;if(r)applyTo(r)}catch(e){}}));
applyTheme();

$('md').value=nextDate();
drawPlayers();drawAdded();
if(added.length)refreshPages();else renderStats();
const h=+location.hash.slice(1);if(h>0&&h<tabs.length)pick(h);
