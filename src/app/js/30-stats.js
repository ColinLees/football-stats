// <stats>
// Table corrections for a season (data/seasons/<year>/adjustments.json). Empty when a season has none.
const ADJ_SRC=META.adjustments||{players:{}},ADJ_DATE=ADJ_SRC.from_date||'9999-12-31',ADJ_PTS={},ADJ_W={};
Object.keys(ADJ_SRC.players||{}).forEach(p=>{const a=ADJ_SRC.players[p];ADJ_W[p]=a.wins;ADJ_PTS[p]=3*a.wins+a.draws});
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function records(d){
 const R={};
 d.forEach((m,i)=>{const w=m.result.winner;
  [[m.whites,'Whites'],[m.colours,'Colours']].forEach(([team,side])=>team.forEach(p=>{
   (R[p]||(R[p]=[])).push({i,date:m.match_date,r:w==='Draw'?'D':w===side?'W':'L',inf:!!m.result.inferred});}));});
 return R;
}
function longest(seq,test){let best=0,c=0;seq.forEach(x=>{c=test(x)?c+1:0;if(c>best)best=c});return best}
function curRun(seq){if(!seq.length)return{t:'',n:0};const l=seq[seq.length-1];let n=0;for(let i=seq.length-1;i>=0&&seq[i]===l;i--)n++;return{t:l,n}}
function curUnbeaten(seq){let n=0;for(let i=seq.length-1;i>=0&&seq[i]!=='L';i--)n++;return n}
function formRows(d,min){
 const R=records(d),n=d.length;
 return Object.keys(R).filter(p=>R[p].length>=min).map(p=>{
  const g=R[p],seq=g.map(x=>x.r),l5=g.slice(-5),run=curRun(seq);
  return {p,P:g.length,l5,pts:l5.reduce((a,x)=>a+(x.r==='W'?3:x.r==='D'?1:0),0),run,
   runv:run.t==='W'?run.n:run.t==='L'?-run.n:0,unb:curUnbeaten(seq),
   bw:longest(seq,x=>x==='W'),bu:longest(seq,x=>x!=='L'),bl:longest(seq,x=>x==='L'),
   away:n-1-g[g.length-1].i};});
}
function pairStats(d,a,b){
 const o={tog:{W:0,D:0,L:0,list:[]},opp:{W:0,D:0,L:0,list:[]}};
 d.forEach((m,i)=>{
  const sa=m.whites.includes(a)?'Whites':m.colours.includes(a)?'Colours':null,sb=m.whites.includes(b)?'Whites':m.colours.includes(b)?'Colours':null;
  if(!sa||!sb)return;
  const w=m.result.winner,r=w==='Draw'?'D':w===sa?'W':'L',k=sa===sb?'tog':'opp';
  o[k][r]++;o[k].list.push({i,date:m.match_date,r,inf:!!m.result.inferred,ws:m.result.whites_score,cs:m.result.colours_score});});
 return o;
}
function pairGrid(d,reg){
 const g={};reg.forEach(x=>{g[x]={};reg.forEach(y=>g[x][y]={tog:[0,0,0],opp:[0,0,0]})});
 d.forEach(m=>{const w=m.result.winner,side={};
  m.whites.forEach(p=>side[p]='Whites');m.colours.forEach(p=>side[p]='Colours');
  reg.forEach(x=>{if(!side[x])return;reg.forEach(y=>{if(x===y||!side[y])return;
   const k=side[x]===side[y]?'tog':'opp',c=g[x][y][k];c[0]++;
   if(w==='Draw')c[2]++;else if(w===side[x])c[1]++;});});});
 return g;
}
function raceData(d){
 const S={},adj=d.findIndex(m=>m.match_date>=ADJ_DATE),rows=[];
 d.forEach((m,i)=>{const w=m.result.winner;
  [[m.whites,'Whites'],[m.colours,'Colours']].forEach(([team,side])=>team.forEach(p=>{
   const s=S[p]||(S[p]={P:0,W:0,Pts:0});s.P++;if(w==='Draw')s.Pts++;else if(w===side){s.W++;s.Pts+=3}}));
  const a=Object.keys(S).map(p=>{const s=S[p],x=adj>=0&&i>=adj&&p in ADJ_PTS;
   return {p,Pts:s.Pts+(x?ADJ_PTS[p]:0),W:s.W+(x?ADJ_W[p]:0),P:s.P}});
  a.sort((x,y)=>y.Pts-x.Pts||y.W-x.W||x.P-y.P||cmp(x.p,y.p));
  const pts={},rank={};a.forEach((s,k)=>{pts[s.p]=s.Pts;rank[s.p]=k+1});rows.push({pts,rank});});
 return rows;
}
// </stats>
