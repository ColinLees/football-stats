// Runs the pure functions from the app template in Node.
// Usage: node js_harness.js <src/app folder> <matches.json> [adjustments.json]
// Prints one JSON object with results for the Python tests.
const fs = require('fs');
// argv[2] is the folder src/app. The harness reads every file in js/ in name order.
const jsDir = process.argv[2] + '/js';
const html = fs.readdirSync(jsDir).sort().map(f => fs.readFileSync(jsDir + '/' + f, 'utf8')).join('');
const data = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const d = data.matches;
// argv[4] is the adjustments file of the season (optional). The page gets it as META.adjustments.
const adjFile = process.argv[4] ? JSON.parse(fs.readFileSync(process.argv[4], 'utf8')) : null;
const META = { schema_version: 2, season: data.season, adjustments: adjFile && { from_date: adjFile.from_date, players: adjFile.players } };
d.forEach(m => { m.result.inferred = m.result.source === 'inferred'; });
function block(name) {
  const a = html.indexOf('// <' + name + '>'), b = html.indexOf('// </' + name + '>');
  if (a < 0 || b < 0) throw new Error('block not found: ' + name);
  return html.slice(a, b);
}
const code = 'const cmp=(a,b)=>a<b?-1:a>b?1:0;\n' +
  block('compute') + block('stats') + block('predict') +
  '\nreturn {compute,raceData,walkForward,toM};';
const f = new Function('META', code)(META);
// The player profile function lives in the profile page, between // <profile> markers.
const pageText = fs.readFileSync(process.argv[2] + '/../pages/player-profile.html', 'utf8');
const pa = pageText.indexOf('// <profile>'), pb = pageText.indexOf('// </profile>');
const profile = new Function(pageText.slice(pa, pb) + '\nreturn profile;')();
const prof = {};
['Matt', 'Colin', 'Sam'].forEach(p => { prof[p] = profile(f.toM(d), p); });
const c = f.compute(d);
const race = f.raceData(d);
const wf = f.walkForward(d, { lambda: 8 }, 10);
let hit = 0, decisive = 0, colours = 0;
wf.forEach((p, i) => {
  if (!p) return;
  const w = d[i].result.winner;
  if (w === 'Draw') return;
  decisive++;
  if (w === 'Colours') colours++;
  const pick = p.w > p.c ? 'Whites' : 'Colours';
  if (pick === w) hit++;
});
console.log(JSON.stringify({ prof, heat: c.heat, final: race[race.length - 1], hit, decisive, colours }));
