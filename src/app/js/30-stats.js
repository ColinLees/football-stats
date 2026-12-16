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
