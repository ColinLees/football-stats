// ---- stats tabs
const fmtS=s=>new Date(s+'T00:00:00').toLocaleDateString('en-GB',{day:'numeric',month:'short'});
const chip=(x,extra)=>'<span class="c '+x.r+(x.inf?' inf':'')+'" title="'+fmtS(x.date)+(x.inf?' (inferred result)':'')+'">'+x.r+'</span>';
const gamesMap=d=>{const R=records(d),G={};Object.keys(R).forEach(p=>G[p]=R[p].length);return G};

// Title race
const rs={mode:'pts',sel:null};
let rview=null;
function renderRace(){
 const d=merged(),n=d.length,rows=raceData(d),last=rows[n-1],G=gamesMap(d);
 const cand=Object.keys(last.pts).filter(p=>G[p]>=10).sort((a,b)=>last.pts[b]-last.pts[a]||cmp(a,b));
 if(!rs.sel)rs.sel=cand.slice(0,5);
 rs.sel=rs.sel.filter(p=>cand.includes(p));
 const sel=cand.filter(p=>rs.sel.includes(p));
 $('rc-p').innerHTML=cand.map(p=>{const k=sel.indexOf(p);
  return '<button type="button" data-p="'+esc(p)+'" aria-pressed="'+(k>=0)+'"'+(k<0&&sel.length>=8?' disabled':'')+'>'+
  (k>=0?'<span class="dot" style="background:var(--s'+k+')"></span>':'')+esc(p)+' <span class="mu">'+last.pts[p]+'</span></button>'}).join('');
 document.querySelectorAll('input[name=rm]').forEach(r=>r.checked=r.value===rs.mode);
 const W=1000,H=440,L=46,R=118,T=14,B=30,pw=W-L-R,ph=H-T-B,x=i=>L+(n>1?pw*i/(n-1):0);
 if(!sel.length){$('rc-c').innerHTML='<p class="mu">Choose at least one player.</p>';rview=null;return}
 const vals=p=>rows.map(r=>r[rs.mode==='pts'?'pts':'rank'][p]);
 let lo,hi,ticks=[];
 if(rs.mode==='pts'){hi=Math.max(...sel.map(p=>Math.max(...vals(p).filter(v=>v!=null))));
  const st=hi>60?20:hi>30?10:5;hi=Math.ceil(hi/st)*st;lo=0;for(let v=0;v<=hi;v+=st)ticks.push(v);}
 else{hi=Math.max(...sel.map(p=>Math.max(...vals(p).filter(v=>v!=null))));lo=1;const st=Math.ceil(hi/8);for(let v=1;v<=hi;v+=st)ticks.push(v);}
 const y=v=>rs.mode==='pts'?T+ph*(1-(v-lo)/((hi-lo)||1)):T+ph*((v-lo)/((hi-lo)||1));
 let s='<svg id="rsvg" viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+(rs.mode==='pts'?'Points':'Rank')+' after each match for the chosen players">';
 ticks.forEach(v=>{s+='<line class="gr" x1="'+L+'" x2="'+(W-R)+'" y1="'+y(v)+'" y2="'+y(v)+'"/><text x="'+(L-8)+'" y="'+(y(v)+4)+'" text-anchor="end">'+v+'</text>'});
 let pm='';d.forEach((m,i)=>{const mo=m.match_date.slice(0,7);if(mo!==pm){pm=mo;
  s+='<text x="'+x(i)+'" y="'+(H-10)+'" text-anchor="middle">'+new Date(m.match_date+'T00:00:00').toLocaleDateString('en-GB',{month:'short'})+'</text>'}});
 const ends=[];
 sel.forEach((p,k)=>{let path='',first=true;
  rows.forEach((r,i)=>{const v=r[rs.mode==='pts'?'pts':'rank'][p];if(v==null)return;path+=(first?'M':'L')+x(i).toFixed(1)+' '+y(v).toFixed(1)+' ';first=false});
  s+='<path class="ln" d="'+path+'" style="stroke:var(--s'+k+')"/>';
  ends.push({p,k,y:y(vals(p)[n-1])});});
 ends.sort((a,b)=>a.y-b.y);for(let i=1;i<ends.length;i++)if(ends[i].y-ends[i-1].y<13)ends[i].y=ends[i-1].y+13;
 ends.forEach(e=>{s+='<text class="lab" x="'+(W-R+8)+'" y="'+(e.y+4)+'" style="fill:var(--s'+e.k+')">'+esc(e.p)+' '+(rs.mode==='pts'?last.pts[e.p]:'#'+last.rank[e.p])+'</text>'});
 s+='<line id="vl" y1="'+T+'" y2="'+(H-B)+'" stroke="currentColor" stroke-opacity=".35" visibility="hidden"/></svg><div id="tip" hidden></div>';
 $('rc-c').innerHTML=s;
 rview={n,rows,sel,x,W,L,R,d};
}
function raceMove(e){
 const v=rview;if(!v)return;const svg=$('rsvg'),r=svg.getBoundingClientRect(),px=(e.clientX-r.left)*v.W/r.width;
 let i=Math.round((px-v.L)/((v.W-v.L-v.R)/(v.n-1||1)));i=Math.max(0,Math.min(v.n-1,i));
 const vl=$('vl');vl.setAttribute('x1',v.x(i));vl.setAttribute('x2',v.x(i));vl.setAttribute('visibility','visible');
 const row=v.rows[i],key=rs.mode==='pts'?'pts':'rank',m=v.d[i];
 const list=v.sel.filter(p=>row[key][p]!=null).sort((a,b)=>rs.mode==='pts'?row.pts[b]-row.pts[a]:row.rank[a]-row.rank[b]||cmp(a,b));
 const tip=$('tip');tip.hidden=false;
 tip.innerHTML='<b>Match '+(i+1)+' &middot; '+fmtS(m.match_date)+(m.result.inferred?' (inferred)':'')+'</b>'+list.map(p=>'<div><span class="dot" style="background:var(--s'+v.sel.indexOf(p)+')"></span>'+esc(p)+': '+(rs.mode==='pts'?row.pts[p]+' pts':'#'+row.rank[p])+'</div>').join('');
 const cw=$('rc-c').getBoundingClientRect(),left=e.clientX-cw.left+14,tw=tip.offsetWidth;
 tip.style.left=(left+tw>cw.width?e.clientX-cw.left-tw-14:left)+'px';tip.style.top=Math.max(0,e.clientY-cw.top-20)+'px';
}
$('rc-c').addEventListener('pointermove',e=>{if(e.target.closest('svg'))raceMove(e)});
$('rc-c').addEventListener('pointerleave',()=>{const t=$('tip'),vl=$('vl');if(t)t.hidden=true;if(vl)vl.setAttribute('visibility','hidden')});
$('rc-p').addEventListener('click',e=>{const b=e.target.closest('button[data-p]');if(!b||b.disabled)return;
 const p=b.dataset.p;rs.sel=rs.sel.includes(p)?rs.sel.filter(x=>x!==p):rs.sel.concat([p]);renderRace()});
document.querySelectorAll('input[name=rm]').forEach(r=>r.addEventListener('change',()=>{rs.mode=r.value;renderRace()}));
$('rc-top').addEventListener('click',()=>{rs.sel=null;renderRace()});
$('rc-none').addEventListener('click',()=>{rs.sel=[];renderRace()});

// Form and streaks
const fs={k:'pts',asc:false};
const FCOLS=[['p','Player','l'],['P','P'],['pts','Last 5'],['pts2','Pts'],['runv','Run'],['unb','Unbeaten'],['bw','Best wins'],['bu','Best unbeaten'],['bl','Worst losing']];
function renderForm(){
 const d=merged(),min=Math.max(1,Math.floor(+$('fm').value)||10),rows=formRows(d,min);
 const key=fs.k==='pts2'?'pts':fs.k;
 rows.sort((a,b)=>{let c=key==='p'?cmp(a.p,b.p):a[key]-b[key];if(!fs.asc)c=-c;return c||b.pts-a.pts||b.P-a.P||cmp(a.p,b.p)});
 let h='<tr>'+FCOLS.map(c=>'<th class="'+(c[2]||'')+' '+(c[0]===fs.k?'on':'')+'" data-k="'+c[0]+'">'+c[1]+(c[0]===fs.k?(fs.asc?' ▲':' ▼'):'')+'</th>').join('')+'</tr>';
 rows.forEach(r=>{
  const run=r.run.n?(r.run.t+r.run.n):'';
  h+='<tr class="'+(r.away>=8?'off':'')+'"'+(r.away>=8?' title="Has not played in the last '+r.away+' matches"':'')+'><td class="l"><b>'+esc(r.p)+'</b></td><td>'+r.P+'</td><td>'+r.l5.map(chip).join('')+'</td><td><b>'+r.pts+'</b></td>'+
   '<td><span class="'+(r.run.t==='W'?'up':r.run.t==='L'?'dn':'mu')+'">'+run+'</span></td><td>'+r.unb+'</td><td>'+r.bw+'</td><td>'+r.bu+'</td><td>'+r.bl+'</td></tr>';});
 $('ft').innerHTML=h||'';
 $('fn').textContent=rows.length?'':'No players have that many games.';
}
$('ft').addEventListener('click',e=>{const th=e.target.closest('th');if(!th)return;const k=th.dataset.k;
 if(k===fs.k)fs.asc=!fs.asc;else{fs.k=k;fs.asc=k==='p'}renderForm()});
$('fm').addEventListener('input',renderForm);

// Head to head
const hs={a:null,b:null,mode:'opp',min:8};
function renderH2H(){
 const d=merged(),G=gamesMap(d),names=Object.keys(G).sort((a,b)=>G[b]-G[a]||cmp(a,b));
 if(!names.includes(hs.a))hs.a=names[0];if(!names.includes(hs.b)||hs.b===hs.a)hs.b=names.find(p=>p!==hs.a);
 const opts=sel=>names.map(p=>'<option value="'+esc(p)+'"'+(p===sel?' selected':'')+'>'+esc(p)+' ('+G[p]+')</option>').join('');
 $('ha').innerHTML=opts(hs.a);$('hb').innerHTML=opts(hs.b);
 const o=pairStats(d,hs.a,hs.b),A=esc(hs.a),Bn=esc(hs.b);
 const card=(t,k,txt)=>{const x=o[k],g=x.W+x.D+x.L,pc=g?Math.round(100*x.W/g):0;
  return '<div class="card"><h2>'+t+'</h2>'+(g?'<div class="big">'+pc+'%</div><div>'+txt(x,g)+'</div><div class="bar" aria-hidden="true"><i style="width:'+pc+'%"></i></div>':'<p class="mu" style="margin:0">They have not played in this way yet.</p>')+'</div>'};
 const rec=x=>x.W+' won, '+x.D+' drawn, '+x.L+' lost';
 let h='<div class="kp">'+
  card('On opposite teams','opp',(x,g)=>A+"'s team: "+rec(x)+' in '+g+' games')+
  card('On the same team','tog',(x,g)=>'Together: '+rec(x)+' in '+g+' games')+'</div>';
 const all=o.opp.list.map(x=>Object.assign({k:'Against'},x)).concat(o.tog.list.map(x=>Object.assign({k:'Together'},x))).sort((a,b)=>b.i-a.i);
 h+='<details style="margin-top:4px"><summary>All '+all.length+' matches</summary>'+all.map(x=>'<div class="am">'+chip(x)+' <span class="t">Match '+(x.i+1)+' &middot; '+fmtS(x.date)+' &middot; '+x.k+(x.ws!=null?' &middot; '+Math.max(x.ws,x.cs)+'-'+Math.min(x.ws,x.cs):'')+'</span></div>').join('')+'</details>';
 $('hd').innerHTML=h;
 // grid
 const reg=names.filter(p=>G[p]>=regThreshold(d.length)),g=pairGrid(d,reg),mk=hs.mode;
 let t='<tr><th class="r"></th>'+reg.map(p=>'<th class="v">'+esc(p)+'</th>').join('')+'</tr>';
 reg.forEach(x=>{t+='<tr><th class="r">'+esc(x)+'</th>'+reg.map(y=>{
  if(x===y)return '<td class="x"></td>';
  const c=g[x][y][mk],gm=c[0];
  if(gm<hs.min)return '<td class="n" title="'+esc(x)+' and '+esc(y)+': '+gm+' games, below the minimum">'+(gm?'·':'')+'</td>';
  const p=c[1]/gm,al=(Math.abs(p-0.5)*2*0.6).toFixed(2),col=p>=0.5?'--upc':'--dnc';
  return '<td data-a="'+esc(x)+'" data-b="'+esc(y)+'" style="background:rgba(var('+col+'),'+al+')" title="'+esc(x)+' and '+esc(y)+': '+c[1]+' won, '+c[2]+' drawn, '+(gm-c[1]-c[2])+' lost in '+gm+' games">'+Math.round(100*p)+'</td>'}).join('')+'</tr>'});
 $('hg').innerHTML=t;
}
$('ha').addEventListener('change',()=>{hs.a=$('ha').value;renderH2H()});
$('hb').addEventListener('change',()=>{hs.b=$('hb').value;renderH2H()});
$('hsw').addEventListener('click',()=>{const t=hs.a;hs.a=hs.b;hs.b=t;renderH2H()});
$('hm').addEventListener('change',()=>{hs.mode=$('hm').value;renderH2H()});
$('hmin').addEventListener('input',()=>{hs.min=Math.max(1,Math.floor(+$('hmin').value)||8);renderH2H()});
$('hg').addEventListener('click',e=>{const td=e.target.closest('td[data-a]');if(!td)return;hs.a=td.dataset.a;hs.b=td.dataset.b;renderH2H();$('hd').scrollIntoView({block:'center',behavior:'smooth'})});
function renderStats(){renderRace();renderForm();renderH2H();predictRefresh();pickerRefresh()}

