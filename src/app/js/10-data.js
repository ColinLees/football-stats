const META=@@META@@;
const PLAYERS=@@PLAYERS@@;
const SEASONS=@@SEASONS@@;  // [{year, href}] for the season menu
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
// A locked season takes no new matches, so added matches kept in this browser for it are dropped.
if(META.locked&&added.some(m=>m.match_date.slice(0,4)===String(META.season))){added=added.filter(m=>m.match_date.slice(0,4)!==String(META.season));save()}
const inSeason=m=>m.match_date.slice(0,4)===String(META.season);
// Matches the page uses: the saved ones plus the added ones that belong to this season. Added matches of another year wait for their own season.
const merged=()=>BASE.concat(added.filter(inSeason)).map((m,i)=>[m,i]).sort((a,b)=>cmp(a[0].match_date,b[0].match_date)||a[1]-b[1]).map(x=>x[0]);

