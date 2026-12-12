const META=@@META@@;
const PLAYERS=@@PLAYERS@@;
// The data file stores result.source (chat, inferred or manual). The page uses a derived flag, result.inferred.
const norm=m=>{const r=m.result;if(!r.source)r.source=r.inferred?'inferred':'manual';r.inferred=r.source==='inferred';return m};
const BASE=@@BASE@@.map(norm);
const KEY='tuesdayFootballAddedMatches';
const cmp=(a,b)=>a<b?-1:a>b?1:0;
let store={};try{store=window.localStorage}catch(e){}
let canSave=true;
function load(){try{return JSON.parse(store.getItem(KEY)||'[]').map(norm)}catch(e){return []}}
function save(){try{store.setItem(KEY,JSON.stringify(added));canSave=true}catch(e){canSave=false}}
let added=load();
const merged=()=>BASE.concat(added).map((m,i)=>[m,i]).sort((a,b)=>cmp(a[0].match_date,b[0].match_date)||a[1]-b[1]).map(x=>x[0]);

