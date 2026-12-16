// ---- stats tabs
const fmtS=s=>new Date(s+'T00:00:00').toLocaleDateString('en-GB',{day:'numeric',month:'short'});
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

function renderStats(){renderRace();predictRefresh();pickerRefresh()}

