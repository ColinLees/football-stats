// ---- stats tabs
const gamesMap=d=>{const R=records(d),G={};Object.keys(R).forEach(p=>G[p]=R[p].length);return G};

function renderStats(){predictRefresh();pickerRefresh()}

