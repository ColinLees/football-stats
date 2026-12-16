// <stats>
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function records(d){
 const R={};
 d.forEach((m,i)=>{const w=m.result.winner;
  [[m.whites,'Whites'],[m.colours,'Colours']].forEach(([team,side])=>team.forEach(p=>{
   (R[p]||(R[p]=[])).push({i,date:m.match_date,r:w==='Draw'?'D':w===side?'W':'L',inf:!!m.result.inferred});}));});
 return R;
}
// </stats>
