# Tuesday football stats

Statistics for the weekly Tuesday football group. Two teams, Whites and Colours, play each week.
The site is a Blazor WebAssembly application written in C#. It shows the league table, a title race chart,
a teammate heat map and a player profile. On your own computer it also has a match predictor, a team picker,
a form to add a game day, and settings.

The public site is https://colinlees.github.io/football-stats/.

## Quick start

You need the .NET SDK 10 (`dotnet --version`). Run these commands from the project folder.

```powershell
dotnet run --project src/Football.Cli -- serve
```

The first run builds the site into `site/`. It takes a minute. Then the command opens the site in your browser. Press Ctrl+C in the terminal to stop it.

In this file, `football <command>` means `dotnet run --project src/Football.Cli -- <command>`.
To make a short command, run `function football { dotnet run --project src/Football.Cli -- @args }` in PowerShell.

## Commands

| Command | Purpose |
|---|---|
| `football validate [--season YEAR]` | Checks the match data and `data/players.json`. It prints each problem and stops with an error code. |
| `football serve [--port N] [--public] [--no-open] [--rebuild]` | Runs the site on `127.0.0.1` only. It shows the local tabs and saves matches. `--public` shows the public site only, read only, as GitHub Pages will show it. `--rebuild` builds the site again. |
| `football add-player "Name"` | Adds a name to `data/players.json`. It refuses a name that is already in use. |
| `football lock YEAR [--unlock]` | Locks a season, or unlocks it. |
| `football build-data --out FOLDER` | Copies the data files and `index.json` to a folder. The web project uses this command. |

Add `--data FOLDER` to a command to use a different data folder.

## Tests

```powershell
dotnet test tests/Football.Tests
```

The tests compare the C# results with reference files made once from the earlier JavaScript and Python code. They also check the validator, the lock checksum and the save code.

## Publish on GitHub Pages

The workflow `.github/workflows/pages.yml` runs the tests, checks the data, publishes `src/Football.Web` and deploys it. It runs on each push to `main`. The published site has the four public pages. The local tabs do not show, because the save server is not there.

Set up once:

1. Create a new GitHub repository. Choose a personal account, not a company account. Pages sites are public, even from a private repository, on most plans.
2. Run `git remote add origin <repository URL>` and `git push -u origin main`.
3. In the repository, open Settings, then Pages. Set Source to "GitHub Actions".
4. Open the Actions tab. The first run publishes the site.

The site shows first names of the players. Ask the group before you publish.

## Seasons

Each year has its own folder in `data/seasons/`, for example `data/seasons/2026/`. The newest season is the default. Every page has a Season menu to see the older years.

To start a new season, add the first match of the new year in the Add a game day tab. Use **Save to project**. The server creates `data/seasons/<year>/matches.json`. Dates in a season must be in that year.

A season with an empty `matches` list is upcoming, for example `data/seasons/2027/matches.json`. It shows in the Season menu, and its pages say that the season has not started. The first match you save for it makes it a normal season.

A season can have an `adjustments.json` file. It lists wins and draws to add to some players from one date, and the text for the footnote. See `data/seasons/2026/adjustments.json`.

When a season ends, lock it: `football lock 2026`. A locked season keeps a fingerprint of its matches and `adjustments.json`. The data check fails if either file changes. The server refuses to add matches to it. To fix a mistake on purpose, run `football lock 2026 --unlock`, fix it, and lock it again.

The word "regular" means a player who played in about a third of the matches of the season so far.

## Where things are

| Folder | Content |
|---|---|
| `data/seasons/<year>/` | One folder for each season: `matches.json`, and optional `adjustments.json`. |
| `data/players.json` | The list of known players. |
| `src/Football.Core/` | The logic: data files, validator, lock checksum, statistics, predictor, save code. |
| `src/Football.Cli/` | The `football` program and the local server. |
| `src/Football.Web/` | The Blazor WebAssembly site. |
| `tests/Football.Tests/` | The tests and the reference files in `reference/`. |
| `docs/` | `project-notes.md` (how the project works). |
| `site/` | The site that `football serve` builds. It is generated and not committed. |
| `private/` | An old chat export and a phone number map. Never commit this folder. |

## Add a match

1. Run `football serve`.
2. Go to the **Add a game day** tab. Enter the date, the players on each team, the winner, and the score if you have one.
3. Press **Save to project** to write `matches.json` and make a git commit. Press **Save and publish** to do the same and also push to GitHub. The workflow then updates the public site.
4. Press Ctrl+C in the terminal to stop the server.

The server checks the data first and stops on an error. It only adds matches after the last one. It does not change old matches. It refuses to save if `matches.json` has uncommitted changes, or if the branch is not `main`.

A new player must be in `data/players.json` first. Run `football add-player "Name"`, then commit that file.

Matches that you add in the page are kept only in your browser until you save them. **Export this season (JSON)** saves them to a file.

## Rules for the data

- The league table and the title race show a correction for Colin and Alex W (one more win and one fewer draw from match 44 of 2026), with an asterisk. See `docs/project-notes.md`, section 4.
- The match predictor has little proven skill. The page says so.

## Privacy

The old chat export has phone numbers and personal messages. It must stay in `private/`. Do not publish it.
