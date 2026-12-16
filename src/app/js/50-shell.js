

const tabs=[...document.querySelectorAll('[role=tab]')],frames=[...document.querySelectorAll('iframe')],addPane=document.getElementById('add');
const panes=tabs.map(b=>document.getElementById(b.dataset.pane));
const templates=frames.map(f=>f.getAttribute('srcdoc'));
// On a narrow screen the tab bar scrolls sideways. Scroll the bar, not the page, so the chosen tab is in view.
function keepTabVisible(b){const bar=b.parentNode;bar.scrollTo({left:b.offsetLeft-(bar.clientWidth-b.offsetWidth)/2,behavior:'smooth'})}
function pick(i){tabs.forEach((b,j)=>b.setAttribute('aria-selected',j==i));panes.forEach((p,j)=>p.hidden=j!=i);history.replaceState(null,'','#'+i);keepTabVisible(tabs[i]);if(panes[i].id==='p-pred')setTimeout(predictRender,20);}
tabs.forEach((b,i)=>b.addEventListener('click',()=>pick(i)));
tabs.forEach((b,i)=>b.addEventListener('keydown',e=>{const n=e.key=='ArrowRight'?i+1:e.key=='ArrowLeft'?i-1:null;if(n!==null&&tabs[n]){pick(n);tabs[n].focus();}}));

function refreshPages(){
 const d=merged(),n=d.length,inf=d.filter(m=>m.result.inferred).length,{heat,thr,nreg}=compute(d);
 let a=patchBetween(templates[0],'const M=',';\nconst t=',JSON.stringify(toM(d)));
 let b=patchBetween(templates[1],'const D=',';const P=',JSON.stringify(heat));
 let c=patchBetween(templates[2],'const M=',';\nconst ADJ=',JSON.stringify(toM(d)));
 let e=patchBetween(templates[3],'const M=',';\nconst ADJ=',JSON.stringify(toM(d)));
 const cnt=s=>s.replace(/(\d+) of the \d+/,inf+' of the '+n).replace(/(\d+) players with \d+\+ games/,nreg+' players with '+thr+'+ games').replace(/\(\d+\+ games\)/,'('+thr+'+ games)').replace(new RegExp('in '+META.season+', \\d+ matches'),'in '+META.season+', '+n+' matches');
 [a,b,c,e].forEach((h,i)=>{frames[i].srcdoc=cnt(h)});
 renderStats();
}


if(META.locked){const lm=document.getElementById('lockmsg');if(lm)lm.hidden=false}
// Season menu: each choice is a link to that season's page. The chosen tab stays chosen.
(function(){const m=document.getElementById('season');if(!m)return;
 m.innerHTML=SEASONS.map(s=>'<option value="'+s.href+'"'+(String(s.year)===String(META.season)?' selected':'')+'>'+s.year+'</option>').join('');
 m.addEventListener('change',()=>{location.href=m.value+location.hash});})();
