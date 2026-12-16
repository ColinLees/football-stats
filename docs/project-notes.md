# Tuesday football stats: project notes

Written 12 Dec 2026 for whoever picks this project up next. Updated the same day, and reorganised into the layout in section 2. It covers what exists, what was fixed, what the owner decided, what is still uncertain, and what to ask the project owner (the person who supplied the data and requested the work) before building more.

## 1. What this project is

The owner is part of a weekly Tuesday football group (organised by Tony Blaikie, who posts a league table at `tonyblaikie.com/football/leader2026.html`). Teams are **Whites** v **Colours**, usually 6 a side. The only record of who played on which team is a WhatsApp group chat: Tony posts a team sheet before each match, announces changes on the day, and sometimes posts the result afterwards.

The work so far turned that chat into structured data and built views on top of it:

1. A match-by-match JSON dataset (44 matches, Jan 13 to Dec 8 2026, 25 players).
2. A way to fill in the 10 matches where no result was posted, using Tony's final league table as a constraint.
3. Four deliverables built from the data: a teammate heat map, a "most common team combinations" page, an individual league table with a match-by-match dropdown, and an Excel workbook with the heat maps and win % per pair.
4. One combined page, `dist/index.html`, with ten tabs. It holds the three pages above and seven new tabs: Title race, Form and streaks, Head to head, Match predictor, Team picker, Add a game day, and Settings. The owner decided that this project stays local to this folder.

## 2. Project layout

```
README.md                         how to build and use the project
data/seasons/2026/
  matches.json                    CURRENT canonical dataset (44 matches; 10 flagged "inferred")
  adjustments.json                optional corrections to the league table from one date (wins and draws added to some players) plus the footnote text
  league-table-tony.json          Tony's final table as corrected by the owner (the constraint used for inference)
  inputs/matches-before-inference.json   same teams, the 10 unknown results set to null
private/                          never committed (see .gitignore)
  2026-whatsapp-chat.md           the source chat (phone numbers of group members)
  phone-number-map.md             who each phone number is
  archive/                        two old versions of the match data, kept only for provenance
src/
  app/index.template.html         the page shell and the tab markup (placeholders for CSS, JS and data)
  app/app.css                     all styles
  app/js/*.js                     the code, one file per area, joined in name order (10-data, 20-compute, 30-stats, 40-predict-model, 50-shell, 60-add-form, 70-local-server, 80-predictor-tab, 85-league-predictions, 90-team-picker, 95-stats-tabs, 99-settings)
  pages/                          templates for the league table, heat map, and combinations pages
tools/
  build_site.py                   ONE command that builds everything into dist/
  infer_missing_results.py        fills the missing results from the league table
  build_workbook.py               builds the Excel workbook into dist/exports/
  chat/                           parse_chat.py and view_chat.py (read the private chat)
  archive/                        build_matches_from_chat.py (old, not maintained)
dist/                             generated, never committed: index.html, three single pages, exports/
docs/                             project-notes.md (this file), chat-reading-rules.md
(tests/ and .github/ are added in phases 2 and 3)
```

The owner decided to keep everything local to this folder for now. Three older copies were published as claude.ai artifacts. They are not updated, so do not use them.

The workbook is built by `tools/build_workbook.py` and needs `pip install -r requirements.txt`. It does not use Tony's table, so the Colin and Alex W issue (section 6) does not affect it.

## 3. Data model

`data/seasons/2026/matches.json` uses data format version 2. It is an object: `{"schema_version": 2, "season": 2026, "matches": [...]}`. The `matches` list holds 44 matches in date order. One match looks like this:

```json
{
  "team_sheet_date": "2026-03-30",
  "match_date": "2026-03-31",
  "whites":  ["Tony", "Colin", "Matt", "Shrav", "Alex P", "Joe"],
  "colours": ["Jon C", "Carl", "Ian", "Mitch", "Aaron", "Alex W"],
  "result": {"winner": "Draw", "whites_score": null, "colours_score": null, "raw_text": null, "source": "inferred"},
  "notes": "Revised on the day: ..."
}
```

- `winner` is `"Whites"`, `"Colours"` or `"Draw"`. Scores and `raw_text` are null when Tony didn't post them.
- `source` says where the result came from. `chat`: Tony posted it. `inferred`: no result was posted and the winner was deduced from the league table (section 6). `manual`: a person typed it in the Add a game day tab. 10 matches are inferred; 34 come from the chat. The page uses a flag `result.inferred` that it derives from `source`. `data/seasons/2026/inputs/matches-before-inference.json` has `result: null` for those 10 instead.
- The match date is unique. It is the id of the match. There is no separate id field.
- `data/players.json` lists every known player with aliases, an `active` flag and a note. The validator rejects a name that is not in the list. Add a player with `python tools/add_player.py "Name"`.
- `team_sheet_date` is the date of the **last full team sheet**. Small on-the-day changes are recorded in `notes` and in the team lists, not as a new sheet date.
- `teams` are the **final teams that played**, after substitutions, not the first sheet posted.
- Totals: Colours 22 wins, Whites 15, Draws 7 (including inferred). Cancelled weeks with no match: 21 Apr, 19 May, 26 May, 24 Nov.
- Matches with a winner but no score: 27 Jan, 16 Jun (draw), 21 Jul. The 10 inferred matches have no score either.
- Team sizes: normally 6 v 6. Exceptions are 5 May (6 v 5), 6 Oct (7 v 7), 20 Oct and 27 Oct (5 v 5) and 1 Dec (7 v 6).

### Scoring and definitions used everywhere
- League points: 3 win, 1 draw, 0 loss. Ties: points, then wins, then fewer games played, then name.
- "Games played" counts every match a player was on a team in, including the 10 with unknown results.
- "Regular" = 15 or more games (16 players).
- Win % together = wins / games together. A draw is a game but not a win.

## 3b. Seasons

One folder per year in `data/seasons/`. The newest season is the default page. A season with no matches is skipped. A match dated in a new year, saved through the local server, creates that season. Table corrections for a season are in its `adjustments.json` (the build checks it). A season can be locked with `tools/lock_season.py` (it adds `locked` and `lock_checksum` to `matches.json`). 2026 was locked on 16 Dec 2026 with 45 matches. `tools/infer_missing_results.py` and `tools/build_workbook.py` still work on 2026 only.

## 4. Reading the chat: rules that matter

See `docs/chat-reading-rules.md` for the name rules and the list of substitutions. The phone number map is private (`private/phone-number-map.md`) and is not in the repository.

## 5. Fixes already in place (and what they replaced)

The chat was first converted into a file supplied by the owner (`raw_match_data_2-v2_original_flawed.json`, produced elsewhere). The owner deleted that file and the other old versions on 16 Dec 2026, after the 2026 season was locked.

| Issue | Fix |
|---|---|
| 31 Mar: v2 removed Alex W instead of Tom W | Corrected to Tom W dropping out (see section 4). This was the only team difference between v2 and the chat. It made Tom W's and Alex W's games-played counts match Tony's table. |
| `team_sheet_date` for 31 Mar and 8 Dec | Now the last full sheet date (30 Mar, 7 Dec), with the changes in `notes`. |
| Missing results (null) | Filled by inference and marked `source: "inferred"` (section 6). v3 of the file had a first, weaker version of this. |
| "Matt new" merged into Matt | Kept separate; the owner confirmed he isn't in the table. |
| Alex P games played | Tony's table showed 24, the owner confirmed it should be 25, which matches the chat. `data/seasons/2026/league-table-tony.json` has 25. |
| Alex P's row in the table didn't add up (9W 5D shown as 35 pts) | The owner fixed it to 10W 5D, 35 pts. |

After these fixes, every player's games-played count matches Tony's table (24 of 24 players in the table; Matt new isn't in it).

## 6. How the missing results were inferred

10 matches have no result in the chat: 13 Jan, 3 Feb, 3 Mar, 17 Mar, 31 Mar, 28 Apr, 5 May, 12 May, 2 Jun, 28 Jul. For each player, the known results give a partial W/D count. The remainder, taken from the table, must come from these 10 games.

`tools/infer_missing_results.py` tries all 3^10 = 59,049 combinations of Whites/Colours/Draw and keeps the one with the smallest total gap to the table's wins and draws per player.

Result (all marked `source: "inferred"`): 13 Jan Whites, 3 Feb Colours, 3 Mar Colours, 17 Mar Whites, 31 Mar Draw, 28 Apr Colours, 5 May Colours, 12 May Colours, 2 Jun Colours, 28 Jul Draw.

- The best fit leaves 4 wins/draws unexplained across all players. The next best leaves 12, and changing any single game costs at least 8 more. The solution is unique and each game is well supported.
- The remaining gap is **Colin and Alex W**. Tony's table gives each of them one more win and one fewer draw than the fit (Colin 20W 6D v 19W 7D, Alex W 16W 5D v 15W 6D). They were on opposite sides in the only drawn game they both played, so one game cannot explain both.

**Checks made on the gap (12 Dec).**
- Every row of Tony's table adds up inside the row (wins x 3 + draws = points), and no row has wins plus draws above games played.
- All 59,049 combinations were tested again. Exactly one combination leaves 2 or fewer players off, and the two players are Colin and Alex W. 22 of 24 players match exactly. The next best combination leaves 8 players off.
- The table has 222 losses in total, and the chat data has 222. The table has 221 wins and the chat has 219 (for the 24 table players). The table has 82 draws and the chat has 84.
- So the table has the same games and the same losses as the chat. Two draws are counted as wins, once for Colin and once for Alex W. The owner confirmed that Tony's table has errors in its arithmetic.

**Decision by the owner.** The chat is correct. The league table page shows Tony's figures for Colin and Alex W with asterisks and a footnote, from match 44 (8 Dec) onward. In the code this is a fixed adjustment of one more win and one fewer draw (two more points) for each of the two players. It is kept for every later match, including any match added in the Add tab. Earlier matches show the chat figures.

After match 44 the page shows Colin 20W 6D 66 points and Alex W 16W 5D 53 points. The chat data alone gives Colin 64 and Alex W 51. If Tony corrects his table, remove the adjustment (`ADJ` and `TT` in `src/pages/league-table.html`, and `ADJ_DATE`, `ADJ_PTS`, `ADJ_W` in `src/app/index.template.html`).

## 7. Tools

Run every tool from any folder with `python tools/<name>.py`. Python 3 is needed. The workbook tool also needs `openpyxl` (`pip install -r requirements.txt`).

| Tool | Purpose |
|---|---|
| `tools/build_site.py` | Builds `dist/`: the combined page `index.html` and the three single pages, for every season in `data/seasons/` (`dist/<year>/`), with the newest season also in `dist/`. It reads `data/seasons/<year>/matches.json` and the templates in `src/`. It also updates the match counts in the page text. It never changes the templates or the data. Use `--data` to build from a different match file. |
| `tools/validate_data.py` | Checks the match data and `players.json`. The build runs the same checks and stops on an error. Run it alone with `python tools/validate_data.py`. |
| `tools/serve_local.py` | Runs the app on `127.0.0.1` only. The Add tab gets Save buttons. The server adds new matches to `matches.json`, rebuilds, commits, and pushes if asked. It rejects a request that did not come from its own page. Tests: `tests/test_serve_local.py`, on a copy of the project with a local git remote. |
| `tools/add_player.py` | Adds a name to `data/players.json`. It refuses a name or alias that is already in use. |
| `tests/` | Run `python -m unittest discover -s tests`. The tests cover the data, the build, and the JavaScript calculations (Node is needed for those). `tests/fixtures/matches-2026-44.json` is a frozen copy of the data for 44 matches. |
| `tools/infer_missing_results.py` | The inference in section 6. It reads the before-inference file and the league table. It writes `inputs/matches-reinferred.json` and never changes `matches.json`. It reproduces `matches.json` exactly (checked on 12 Dec). |
| `tools/build_workbook.py` | Builds `dist/exports/player-combinations-2026.xlsx`. All counts are formulas over a `Match Data` sheet. The file has no stored values, so recalculate it in Excel or LibreOffice before use. |
| `tools/chat/parse_chat.py`, `view_chat.py` | Parse the private chat into messages (saved in `private/messages.pkl`) and print any date range, for reading team sheets and results. |
| `tools/archive/build_matches_from_chat.py` | Old and not maintained. It holds the hand-typed teams and results from the chat. The same data is now in `matches.json`. |

## 8. The deliverables

**Shared page design** (keep consistent): CSS variables `--bg #fafaf8`, `--fg #1d1d1b`, `--mut #6b6b66`, `--bd #dcdcd6`, `--card #fff`, accent hue `15,110,86` (dark mode `80,200,160`), up/down colours `#1b7f5c`/`#c0504d`. Each page supports dark mode, is a single self-contained HTML file with no external scripts, uses `viewport-fit=cover` with safe-area padding, and has a `claude:search` meta tag.

**Combined page** (`dist/index.html`). Tabs, in order: Player league table, Title race, Form and streaks, Head to head, Match predictor, Team picker, Teammate heat map, Team combinations, Add a game day, Settings. The page works offline and follows the system light or dark setting. The address ends in `#0` to `#9` to link to a tab. The first, seventh, and eighth tabs are the original pages inside iframes. The other seven are drawn by the combined page itself. All the data tabs update when a match is added.

- **Player league table**: Played/Won/Drawn/Lost/Points, sortable columns, a dropdown plus arrow buttons to see the table after any match. The dropdown shows only "Match N · date". The banner has the match title, then a line with the result (and "inferred"), then the two team lists. No team name is bold. Rank change arrows compare with the previous match. A green bar marks players in the selected match. Colin and Alex W have asterisks from match 44 (section 6). Under the table, a "Predicted outcome" section shows, for the selected match, the model's chances of a Whites win, a draw, and a Colours win, the model pick, the actual result, and whether the pick was right. A folded list shows every prediction and a total (right picks of decisive matches, against always picking Colours). Each prediction is made only from the matches before it (walk-forward) and needs at least 10 earlier matches, so matches 1 to 10 have none. The league page does not hold the model. The combined page calculates the predictions and sends them to the page with `postMessage` after the page says it is ready, so the section stays hidden when the standalone page is opened alone. On the 44 matches the model picked the winner in 14 of 27 decisive matches (52%). Always picking Colours gave 16 (59%).
- **Title race**: line chart of points or rank after each match. Choose up to 8 players (players with 10 or more games are listed); the default is the top 5. Hover or touch for each match. The order of ranks uses the league table rules, and the Colin and Alex W adjustment is included.
- **Form and streaks**: sortable table with the last 5 results, points from them, the current run, and the best winning, unbeaten, and losing runs. The minimum games setting defaults to 10. Runs count only matches the player was in. Dashed boxes are inferred results. Grey rows did not play in the last 8 matches.
- **Head to head**: pick two players to see their win rate on opposite teams and on the same team, with every match listed. A grid of the regulars shows win % against or together, with a minimum games setting (default 8). Press a grid cell to open that pair.
- **Match predictor**: the user puts players on Whites and Colours (any team sizes, and new names are allowed). The tab shows the chance of a Whites win, a draw, and a Colours win, a likely range for each, and a plain verdict ("Too close to call" when Whites and Colours are within 5 points). See "How the predictor works" below.
- **Team picker**: the user marks who is playing (2 to 16 players, new names allowed) and the tab suggests five balanced splits. Each shows the chances of a Whites win, a draw, and a Colours win. It tests every possible split and ranks them by how close the Whites and Colours chances are, using the Match predictor ratings. **Rule: when Tony and Jon C are both playing, Tony is always on Whites and Jon C is always on Colours.** The rule is the `RULE_W` and `RULE_C` constants in `src/app/index.template.html`. With an odd number of players, the teams differ by one, and the user can choose which team gets the extra player. Shuffle shows other near-equal options. "Open in predictor" sends a split to the Match predictor tab. Balance is only as good as the ratings, which have little proven skill (see the predictor note below).
- **Settings**: changes how every tab looks and saves the choices in the browser (local storage key `tuesdayFootballSettings`). Appearance: same as the device, light, or dark. Colour theme: Pitch green (the default), Ocean blue, Sunset orange, Berry purple, Rose red, Slate grey, and High contrast. Chart and result colours: standard (green and red) or colour-blind friendly (blue and orange). A reset button restores the defaults. The combined page sets CSS variables (`--bg`, `--card`, `--bd`, `--fg`, `--mut`, `--h`, `--up`, `--dn` and others) on its own page and on the three iframes, so the original pages follow the choice. To add a theme, add an entry to `THEMES` in `src/app/index.template.html` with a light and a dark set of colours. Dark accent colours must work with white text on the league table points cells. The standalone pages keep their own default look.
- **Teammate heat map**: grid of games on the same team (diagonal = games played), plus most and least frequent teammates among regulars. Hover for a pair.
- **Team combinations**: most common trios, quartets and fives among the regulars, with W/D/L and win %. Full six-player lineups hardly ever repeat (maximum twice), which is why groups inside teams are used.
- **Add a game day**: a form with the date, the players on each team (the teams can be different sizes), the winner (Whites, Colours, or Draw), an optional score, and optional notes. It checks that the date is after the last match on file and not already used, that each team has a player, and that the score agrees with the winner. New players can be added by name.

**How the predictor works.** The code is in `src/app/js/40-predict-model.js` (the `// <predict>` block). Each player gets a rating. A team score is the sum of its player ratings, plus a fixed Whites v Colours effect. An ordered logistic model turns the score difference into three chances: Whites win, draw, Colours win. The ratings are fitted on all matches on file with a ridge penalty (lambda 8), so ratings stay small. The likely ranges are the 10th to 90th percentile of 40 refits on resampled matches. The user can leave out the inferred results with a checkbox.

**The predictor has little proven skill. Do not remove this warning.** Tests on the 44 matches replayed each match from 15 onward using only the earlier matches (the same test shows on the tab). The model picked the winner in 15 of 24 decisive matches (63%) with lambda 4. Always picking Colours also gave 15 of 24. Log loss was about the same as a simple guess from past win, draw, and loss rates. Alternative models (a shrunk win rate per player, other penalty sizes) did no better. With 44 matches the test is too small to prove or disprove skill. Tony's teams may already be balanced. The likely ranges show only resampling noise, not this weakness, so the tab adds a "Low confidence" note whenever the model does not beat the Colours guess. Rerun the test (`backtest`) as matches are added, and consider time weighting or more data before trusting the output.

**How added matches are stored.** They are saved in the browser (local storage) and are lost if the browser data is cleared. The "Export all matches (JSON)" button downloads the full dataset in the project format. To keep the matches in the project: save the export over `data/seasons/2026/matches.json`, then run `python tools/build_site.py`. Added matches have `source: "manual"`, and the note "Added in the app." unless you write one.

**Standalone pages.** The three source pages still work alone. Their text "44 matches" is fixed in the page, so it is wrong after a rebuild with more matches. The combined page rewrites this text by itself.

**Workbook** (sheets): Summary, Teammate Games (heat map), Win % Together (heat map; minimum games in cell B3, default 5), Pairs (212 pairs with record, filterable), Best & Worst Pairs (min 8 games, with two bar charts), Match Data (source of every formula; yellow rows are inferred results).

Sanity checks if you rebuild (44 matches): league table leaders are Colin 66*, Matt 65, Carl 62 (the chat data alone gives Colin 64); top teammates are Carl and Joe (24 games), Colin and Alex W (23), Tony and Joe (22); lowest regular pair is Tony and Jon C (1 game together). The longest winning run is 6 games (Colin) and the longest unbeaten run is 10 games (Matt). Matt's team won 11 of 14 games against Tony's team.

## 9. Known gaps and risks

1. **Tony's table has arithmetic errors** (section 6). The inference uses it as a constraint. The fit matches 22 of 24 players exactly, so the risk looks small, but the 10 inferred results are not proven.
2. **The 15 Dec match has not been played yet.** The chat export ends on 12 Dec, and the teams are not made. Tony called it the last game of the year and a title decider. Add it as match 45 when it is played (use the Add tab). Tony's table used for inference was "ahead of" that game.
3. **Inferred results are not facts.** Any statistic involving the 10 inferred matches (league points, win % together, form, streaks, head to head) carries that uncertainty. The pages say so, and the workbook flags them in yellow. The owner decided that they stay flagged.
4. **Only 31 of 44 matches have scores.** Any goal statistic would use fewer matches.
5. **Chat parsing is manual.** Team sheets are free text with nicknames and on-the-day edits, so `tools/archive/build_matches_from_chat.py` was hand-entered. A new match must be read and added by hand, using section 4, or entered in the Add tab.
6. **Added matches live in the browser.** Export them and rebuild (section 8) to keep them. Clearing browser data removes them.
7. **Privacy.** The chat export contains phone numbers and personal chatter. Do not publish it.
8. **Jan 13** has no messages at all in the export (no heading for that day), so its team sheet comes from 9 Jan and its result is also inferred. The owner confirmed that the 9 Jan sheet is correct.
9. **Small samples.** Win rates for players with few games are not reliable. The new tabs use minimum game settings for this reason. The Match predictor is the most affected (section 8).

## 10. Decisions made and open questions

**Decided by the owner**
- The owner's own copy of the no-inferred file matches the one in this folder.
- The 13 Jan team sheet (from 9 Jan) is correct.
- Tony's table is the source for final results, but it has arithmetic errors. The chat is correct, and Colin and Alex W show Tony's figures with asterisks (section 6).
- The project lives locally in this folder only.
- Inferred results stay flagged.

**Still open**
- Can Tony's published table (`tonyblaikie.com/football/leader2026.html`) be fetched automatically, or must it be pasted?
- After 15 Dec, does Tony's final table change the 10 inferred results? Run `tools/infer_missing_results.py` again with the new table and the 15 Dec result.
- Will other seasons or years use the same chat?
- Do goals matter enough to build goal difference for the 31 matches that have scores?

**Ideas not built yet**
- Lucky charms: each player's win rate with and without a given teammate.
- Player cards: one page per player with record, best teammates, worst opponents, and form.
- Season story: Whites v Colours balance, draws over time, goals per game, biggest result.
- "Most improved" by month, and an automatic parser for new team sheets.
