# Tuesday football stats: project notes

Notes for whoever picks this project up next. They cover what exists, how the data is stored, how to add game data, and what is still uncertain.

## 1. What this project is

The owner is part of a weekly Tuesday football group. Teams are **Whites** v **Colours**, usually 6 a side. This project holds the match record and builds views on top of it.

The 2026 season was imported from external data and corrected. It is locked. The import is not part of the project as a whole. From 16 Dec 2026 the owner enters all new data with the application (the Add a game day tab and the local server).

What the project builds:

1. A match-by-match JSON dataset for each season (2026: 45 matches, 25 players).
2. A set of pages: a player league table with a match-by-match dropdown, a title race chart, a teammate heat map and a player profile.
3. One combined page, `dist/index.html`, with eight tabs. It holds the four single pages and more tabs: Match predictor, Team picker, Add a game day, and Settings.
4. A public site on GitHub Pages with the four single pages.
5. An Excel workbook with the heat maps and win % per pair (2026 only).

## 2. Project layout

```
README.md                         how to build and use the project
data/players.json                 every known player
data/seasons/<year>/
  matches.json                    the matches of one season (2026 is locked)
  adjustments.json                optional corrections to the league table from one date (wins and draws added to some players) plus the footnote text
private/                          never committed (see .gitignore)
src/
  app/index.template.html         the page shell and the tab markup (placeholders for CSS, JS and data)
  app/app.css                     all styles
  app/js/*.js                     the code, one file per area, joined in name order (10-data, 20-compute, 30-stats, 40-predict-model, 50-shell, 60-add-form, 70-local-server, 80-predictor-tab, 85-league-predictions, 90-team-picker, 95-stats-tabs, 99-settings)
  pages/                          templates for the league table, title race, heat map and player profile pages
tools/                            build, check, lock, serve and workbook tools (section 6)
tests/                            unit tests and fixtures
dist/                             generated, never committed: index.html, four single pages, exports/
public/                           generated, never committed: the public site
docs/                             project-notes.md (this file)
```

The workbook is built by `tools/build_workbook.py` and needs `pip install -r requirements.txt`.

## 3. Data model

`data/seasons/<year>/matches.json` uses data format version 2. It is an object: `{"schema_version": 2, "season": 2026, "matches": [...]}`. The `matches` list holds the matches in date order. One match looks like this:

```json
{
  "match_date": "2026-12-15",
  "whites":  ["Tony", "Colin", "Matt", "Shrav", "Alex P", "Joe"],
  "colours": ["Jon C", "Carl", "Ian", "Mitch", "Aaron", "Alex W"],
  "result": {"winner": "Colours", "whites_score": 7, "colours_score": 8, "raw_text": null, "source": "manual"},
  "notes": "Added in the app."
}
```

- `winner` is `"Whites"`, `"Colours"` or `"Draw"`. Scores are null when they are not known.
- `source` says how the result got into the file. New matches use `manual` (a person typed it in the Add a game day tab). Older 2026 matches carry the label of the import.
- The match date is unique. It is the id of the match. There is no separate id field.
- `data/players.json` lists every known player with aliases, an `active` flag and a note. The validator rejects a name that is not in the list. Add a player with `python tools/add_player.py "Name"`.
- The teams are the **final teams that played**, after substitutions.
- Team sizes: normally 6 v 6. Other sizes are allowed.

### Scoring and definitions used everywhere
- League points: 3 win, 1 draw, 0 loss. Ties: points, then wins, then fewer games played, then name.
- "Games played" counts every match a player was on a team in.
- "Regular" = about a third of the season's games (`regular_threshold` in Python, `regThreshold` in JavaScript; 15 games for 44 matches).
- Win % together = wins / games together. A draw is a game but not a win.

## 4. Seasons

One folder per year in `data/seasons/`. The newest season is the default page. A season whose `matches.json` has an empty `matches` list is **upcoming**: the build writes pages that say the season has not started (`dist/<year>/.upcoming` marks it), the season menu lists it, and the main page stays on the newest season with matches. `data/seasons/2027/` is an upcoming season. The first match saved for it (through the local server) makes it a normal season and the new main page. A match dated in a year with no folder creates that season.

Table corrections for a season are in its `adjustments.json` (the build checks it). 2026 has one: Colin and Alex W each get one more win and one fewer draw from match 44 (8 Dec) onward. The league table and the title race show them with an asterisk and a footnote. The player profile and the heat map count the match data only.

A season can be locked with `tools/lock_season.py` (it adds `locked` and `lock_checksum` to `matches.json`). A locked season cannot be edited, and the build and the server refuse changes to it. 2026 was locked on 16 Dec 2026 with 45 matches. `tools/build_workbook.py` works on 2026 only.

## 5. Adding game data

The owner adds game data in the app: the Add a game day tab and the local server (`python tools/serve_local.py`). The server writes `matches.json`, rebuilds, commits, and pushes if asked. The private chat export and phone number map, if present, stay in `private/` only as a record and are never published.

## 6. Tools

Run every tool from any folder with `python tools/<name>.py`. Python 3 is needed. The workbook tool also needs `openpyxl` (`pip install -r requirements.txt`).

| Tool | Purpose |
|---|---|
| `tools/build_site.py` | Builds `dist/`: the combined page `index.html` and the four single pages, for every season in `data/seasons/` (`dist/<year>/`), with the newest season also in `dist/`. It reads `data/seasons/<year>/matches.json` and the templates in `src/`. It also updates the match counts in the page text. It never changes the templates or the data. Use `--data` to build from a different match file. |
| `tools/validate_data.py` | Checks the match data and `players.json`. The build runs the same checks and stops on an error. Run it alone with `python tools/validate_data.py`. |
| `tools/serve_local.py` | Runs the app on `127.0.0.1` only. The Add tab gets Save buttons. The server adds new matches to `matches.json`, rebuilds, commits, and pushes if asked. It rejects a request that did not come from its own page. With `--public` it builds `public/` and serves it read only on port 8766, to preview the GitHub Pages site. Tests: `tests/test_serve_local.py`, on a copy of the project with a local git remote. |
| `tools/add_player.py` | Adds a name to `data/players.json`. It refuses a name or alias that is already in use. |
| `tests/` | Run `python -m unittest discover -s tests`. The tests cover the data, the build, and the JavaScript calculations (Node is needed for those). `tests/fixtures/matches-2026-44.json` is a frozen copy of the data for 44 matches. |
| `tools/build_workbook.py` | Builds `dist/exports/player-combinations-2026.xlsx`. All counts are formulas over a `Match Data` sheet. The file has no stored values, so recalculate it in Excel or LibreOffice before use. |

## 7. The deliverables

**Shared page design** (keep consistent): CSS variables `--bg #fafaf8`, `--fg #1d1d1b`, `--mut #6b6b66`, `--bd #dcdcd6`, `--card #fff`, accent hue `15,110,86` (dark mode `80,200,160`), up/down colours `#1b7f5c`/`#c0504d`. Each page supports dark mode, is a single self-contained HTML file with no external scripts, uses `viewport-fit=cover` with safe-area padding, and has a `claude:search` meta tag.

**Combined page** (`dist/index.html`). Tabs, in order: Player league table, Title race, Player profile, Teammate heat map, Match predictor, Team picker, Add a game day, Settings. (Form and streaks, Head to head and Team combinations were removed on 16 Dec 2026.) The page works offline and follows the system light or dark setting. The address ends in `#0` to `#7` to link to a tab. The first four tabs are the four single pages inside iframes. The other four are drawn by the combined page itself. All the data tabs update when a match is added.

- **Player league table**: Played/Won/Drawn/Lost/Points, sortable columns, a dropdown plus arrow buttons to see the table after any match. The dropdown shows only "Match N · date". The banner has the match title, then a line with the result, then the two team lists. No team name is bold. Rank change arrows compare with the previous match. A green bar marks players in the selected match. Colin and Alex W have asterisks from match 44 (section 4). Under the table, a "Predicted outcome" section shows, for the selected match, the model's chances of a Whites win, a draw, and a Colours win, the model pick, the actual result, and whether the pick was right. A folded list shows every prediction and a total (right picks of decisive matches, against always picking Colours). Each prediction is made only from the matches before it (walk-forward) and needs at least 10 earlier matches, so matches 1 to 10 have none. The league page does not hold the model. The combined page calculates the predictions and sends them to the page with `postMessage` after the page says it is ready, so the section stays hidden when the standalone page is opened alone. On the 44 matches the model picked the winner in 14 of 27 decisive matches (52%). Always picking Colours gave 16 (59%).
- **Title race** (`src/pages/title-race.html`): line chart of points or rank after each match. Choose up to 8 players (players with 10 or more games are listed); the default is the top 5. Hover or touch for each match. The order of ranks uses the league table rules, and the Colin and Alex W adjustment is included.
- **Match predictor**: the user puts players on Whites and Colours (any team sizes, and new names are allowed). The tab shows the chance of a Whites win, a draw, and a Colours win, a likely range for each, and a plain verdict ("Too close to call" when Whites and Colours are within 5 points). See "How the predictor works" below.
- **Team picker**: the user marks who is playing (2 to 16 players, new names allowed) and the tab suggests five balanced splits. Each shows the chances of a Whites win, a draw, and a Colours win. It tests every possible split and ranks them by how close the Whites and Colours chances are, using the Match predictor ratings. **Rule: when Tony and Jon C are both playing, Tony is always on Whites and Jon C is always on Colours.** The rule is the `RULE_W` and `RULE_C` constants in `src/app/index.template.html`. With an odd number of players, the teams differ by one, and the user can choose which team gets the extra player. Shuffle shows other near-equal options. "Open in predictor" sends a split to the Match predictor tab. Balance is only as good as the ratings, which have little proven skill (see the predictor note below).
- **Player profile** (`src/pages/player-profile.html`): pick a player, or press the Profile link that shows when you hover a row in the league table. It shows the player's record, the team mates they played with most often (top 10, or all), and their win, draw and loss record against every other player (minimum games setting, default 3). Click a heading to sort, or a name to open that player. It counts the match data only, so Colin and Alex W differ from the league table by the correction, and the page says so. Public: yes.
- **Settings**: changes how every tab looks and saves the choices in the browser (local storage key `tuesdayFootballSettings`). Appearance: same as the device, light, or dark. Colour theme: Pitch green (the default), Ocean blue, Sunset orange, Berry purple, Rose red, Slate grey, and High contrast. Chart and result colours: standard (green and red) or colour-blind friendly (blue and orange). A reset button restores the defaults. The combined page sets CSS variables (`--bg`, `--card`, `--bd`, `--fg`, `--mut`, `--h`, `--up`, `--dn` and others) on its own page and on the three iframes, so the original pages follow the choice. To add a theme, add an entry to `THEMES` in `src/app/index.template.html` with a light and a dark set of colours. Dark accent colours must work with white text on the league table points cells. The standalone pages keep their own default look.
- **Teammate heat map**: grid of games on the same team (diagonal = games played), plus most and least frequent teammates among regulars. Hover for a pair.
- **Add a game day**: a form with the date, the players on each team (the teams can be different sizes), the winner (Whites, Colours, or Draw), an optional score, and optional notes. It checks that the date is after the last match on file and not already used, that each team has a player, and that the score agrees with the winner. New players can be added by name.

**How the predictor works.** The code is in `src/app/js/40-predict-model.js` (the `// <predict>` block). Each player gets a rating. A team score is the sum of its player ratings, plus a fixed Whites v Colours effect. An ordered logistic model turns the score difference into three chances: Whites win, draw, Colours win. The ratings are fitted on all matches on file with a ridge penalty (lambda 8), so ratings stay small. The likely ranges are the 10th to 90th percentile of 40 refits on resampled matches.

**The predictor has little proven skill. Do not remove this warning.** Tests on the 44 matches replayed each match from 15 onward using only the earlier matches (the same test shows on the tab). The model picked the winner in 15 of 24 decisive matches (63%) with lambda 4. Always picking Colours also gave 15 of 24. Log loss was about the same as a simple guess from past win, draw, and loss rates. Alternative models (a shrunk win rate per player, other penalty sizes) did no better. With 44 matches the test is too small to prove or disprove skill. Tony's teams may already be balanced. The likely ranges show only resampling noise, not this weakness, so the tab adds a "Low confidence" note whenever the model does not beat the Colours guess. Rerun the test (`backtest`) as matches are added, and consider time weighting or more data before trusting the output.

**How added matches are stored.** They are saved in the browser (local storage) and are lost if the browser data is cleared. The "Export all matches (JSON)" button downloads the full dataset in the project format. To keep the matches in the project: save the export over `data/seasons/2026/matches.json`, then run `python tools/build_site.py`. Added matches have `source: "manual"`, and the note "Added in the app." unless you write one.

**Standalone pages.** The four source pages still work alone. Their text "44 matches" is fixed in the page, so it is wrong after a rebuild with more matches. The combined page rewrites this text by itself.

**Workbook** (sheets): Summary, Teammate Games (heat map), Win % Together (heat map; minimum games in cell B3, default 5), Pairs (212 pairs with record, filterable), Best & Worst Pairs (min 8 games, with two bar charts), Match Data (source of every formula).

Sanity checks if you rebuild (44 matches): league table leaders are Colin 66*, Matt 65, Carl 62; top teammates are Carl and Joe (24 games), Colin and Alex W (23), Tony and Joe (22); lowest regular pair is Tony and Jon C (1 game together). The longest winning run is 6 games (Colin) and the longest unbeaten run is 10 games (Matt). Matt's team won 11 of 14 games against Tony's team.

## 8. Known gaps and risks

1. **Only some matches have scores.** Any goal statistic would use fewer matches.
2. **Added matches live in the browser** until you save them with the local server. Export them and rebuild (section 7) to keep them. Clearing browser data removes them.
3. **Privacy.** Do not publish private files. `private/` is ignored by git. The public site refuses pages that hold raw result text or team sheet dates.
4. **Small samples.** Win rates for players with few games are not reliable. The tabs use minimum game settings for this reason. The Match predictor is the most affected (section 7).

## 9. Decisions made and open questions

**Decided by the owner**
- Game data is entered with the application, not imported.
- 2026 is locked. Colin and Alex W show a correction in the league table (section 4).
- The public site has four pages: Player league table, Title race, Player profile, Teammate heat map.

**Still open**
- Do goals matter enough to build goal difference for the matches that have scores?

**Ideas not built yet**
- Lucky charms: each player's win rate with and without a given teammate.
- Season story: Whites v Colours balance, draws over time, goals per game, biggest result.
- "Most improved" by month.
