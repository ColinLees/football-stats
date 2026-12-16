// <compute>
function toM(d){return d.map(m=>[m.match_date,m.result.winner[0],m.result.whites_score,m.result.colours_score,m.result.inferred?1:0,m.whites,m.colours])}
function pairKey(a,b){return a<b?a+'\u0000'+b:b+'\u0000'+a}
function combos(arr,k){const out=[],cur=[];(function go(s){if(cur.length===k){out.push(cur.slice());return}for(let i=s;i<arr.length;i++){cur.push(arr[i]);go(i+1);cur.pop()}})(0);return out}
// A regular is a player in about a third of the season's matches: 15 of 44 games, scaled to the season so far (at least 2).
function regThreshold(n){return Math.max(2,Math.floor(n*15/44+0.5))}
function compute(d){
 const G={};d.forEach(m=>m.whites.concat(m.colours).forEach(p=>G[p]=(G[p]||0)+1));
 const players=Object.keys(G).sort((a,b)=>G[b]-G[a]||cmp(a,b));
 const thr=regThreshold(d.length),reg=players.filter(p=>G[p]>=thr);
 const C={};
 d.forEach(m=>[m.whites,m.colours].forEach(team=>{const s=team.slice().sort(cmp);
  for(let i=0;i<s.length;i++)for(let j=i+1;j<s.length;j++){const k=pairKey(s[i],s[j]);C[k]=(C[k]||0)+1}}));
 const idx={};players.forEach((p,i)=>idx[p]=i);
 const mat=players.map(()=>players.map(()=>0));
 players.forEach(p=>mat[idx[p]][idx[p]]=G[p]);
 Object.keys(C).forEach(k=>{const [a,b]=k.split('\u0000');mat[idx[a]][idx[b]]=C[k];mat[idx[b]][idx[a]]=C[k]});
 const pairs=combos(reg,2).map(([a,b])=>[C[pairKey(a,b)]||0,a,b]);
 const top=pairs.slice().sort((x,y)=>y[0]-x[0]||cmp(x[1],y[1])).slice(0,10);
 const low=pairs.slice().sort((x,y)=>x[0]-y[0]||cmp(x[1],y[1])).slice(0,10);
 const heat={players,games:players.map(p=>G[p]),mat,top,low};
 const cb={};
 [3,4,5].forEach(k=>{
  const S={};
  d.forEach(m=>{const w=m.result.winner;
   [[m.whites,'Whites'],[m.colours,'Colours']].forEach(([team,side])=>{
    const r=team.filter(p=>reg.includes(p)).sort(cmp);
    combos(r,k).forEach(c=>{const key=c.join('\u0000');const s=S[key]||(S[key]={c,g:0,w:0,d:0});s.g++;
     if(w==='Draw')s.d++;else if(w===side)s.w++;});});});
  const t=Object.values(S).sort((x,y)=>{if(y.g!==x.g)return y.g-x.g;if(y.w!==x.w)return y.w-x.w;
   for(let i=0;i<k;i++){const c=cmp(x.c[i],y.c[i]);if(c)return c}return 0}).slice(0,10);
  cb[k]=t.map(s=>({p:s.c,g:s.g,w:s.w,d:s.d}));});
 return {heat,cb,thr,nreg:reg.length};
}
function patchBetween(s,a,b,json){const i=s.indexOf(a),j=s.indexOf(b,i);if(i<0||j<0)throw new Error('marker not found: '+a);return s.slice(0,i+a.length)+json+s.slice(j)}
// </compute>

