# Tuesday football stats

Statistics for the weekly Tuesday football group. Two teams, Whites and Colours, play each week.
The project turns the match record into one web page with ten tabs: the league table, a title race chart,
form and streaks, head to head records, a match predictor, a team picker, a teammate heat map,
team combinations, a form to add a game day, and settings.

## Quick start

You need Python 3. Run these commands from the project folder.

```powershell
python tools/build_site.py
```

This writes the site to `dist/`. Open `dist/index.html` in a browser. It works offline.

To build the Excel workbook, install the extra package first:

```powershell
pip install -r requirements.txt
python tools/build_workbook.py
```

## Check the data and run the tests

```powershell
python tools/validate_data.py
python -m unittest discover -s tests
```

The build also runs the data checks. It stops if the data has an error. To add a new player name, run `python tools/add_player.py "Name"` first.

## Publish on GitHub Pages

The workflow `.github/workflows/pages.yml` checks the data, runs the tests, builds the site and publishes it. It runs on each push to `main`. Only the league table and the heat map are published. The combined page holds all match data, so it stays local.

Set up once:

1. Create a new GitHub repository. Choose a personal account, not a company account. Pages sites are public, even from a private repository, on most plans.
2. Run `git remote add origin <repository URL>` and `git push -u origin main`.
3. In the repository, open Settings, then Pages. Set Source to "GitHub Actions".
4. Open the Actions tab. The first run publishes the site.

The site shows first names of the players. Ask the group before you publish.

## Seasons

Each year has its own folder in `data/seasons/`, for example `data/seasons/2026/`. The build makes a set of pages for every season in `dist/<year>/`. The newest season is also in the main `dist/` folder, so it is the default. Every page has a Season menu to see the older years. The public site works the same way (`public/<year>/`).

To start a new season, add the first match of the new year in the Add a game day tab. Use **Save to project**. The server creates `data/seasons/<year>/matches.json`. Dates in a season must be in that year.

A season can have an `adjustments.json` file. It lists wins and draws to add to some players from one date, and the text for the footnote. See `data/seasons/2026/adjustments.json`.

When a season ends, lock it: `python tools/lock_season.py 2026`. A locked season keeps a fingerprint of its matches and `adjustments.json`. The data checks, the build and the tests fail if either file changes. The local server refuses to add matches to it, and the Add tab asks for a date in the next year. To fix a mistake on purpose, run `python tools/lock_season.py 2026 --unlock`, fix it, and lock it again.

The word "regular" means a player who played in about a third of the matches of the season so far (15 of 44 matches in 2026).

## Where things are

| Folder | Content |
|---|---|
| `data/seasons/<year>/` | One folder for each season: the match data (`matches.json`), and optional `adjustments.json` (corrections to the league table). |
| `data/players.json` | The list of known players and their aliases. |
| `tests/` | The automatic tests and a frozen copy of the data. |
| `src/` | The page templates. The build copies the data into them. Do not edit `dist/`. |
| `tools/` | The build command and the other tools. |
| `docs/` | `project-notes.md` (how the project works, decisions, known gaps). |
| `private/` | An old chat export and a phone number map, kept as a record. Never commit this folder. |
| `dist/` | The built site. It is generated, so it is not committed. |

## Add a match

Use the local server. It saves the match into the project for you.

1. Run `python tools/serve_local.py`. It opens the app in your browser.
2. Go to the **Add a game day** tab. Enter the date, the players on each team, the winner, and the score if you have one.
3. Press **Save to project** to write `matches.json`, rebuild and make a git commit. Press **Save and publish** to do the same and also push to GitHub. The workflow then updates the public site.
4. Press Ctrl+C in the terminal to stop the server.

The server checks the data first and stops on an error. It only adds matches after the last one. It does not change old matches. It refuses to save if `matches.json` has uncommitted changes, or if the branch is not `main`.

A new player must be in `data/players.json` first. Run `python tools/add_player.py "Name"`, then commit that file.

Without the server, press **Export this season (JSON)** and save the file over `data/seasons/<year>/matches.json`. Matches that you add in the page are kept only in your browser until you save them.

## Rules for the data

- A result with `source` set to `inferred` is an old 2026 result that the league table gave. Pages show these results as inferred. New matches have `source` set to `manual`.
- Tony's league table has arithmetic errors for two players (Colin and Alex W). The league table page shows his figures with an asterisk. See `docs/project-notes.md`, section 6.
- The match predictor has little proven skill. The page says so.

## Privacy

The old chat export has phone numbers and personal messages. It must stay in `private/`. Do not publish it.
Check the notes in `matches.json` for personal details before you publish the data.
