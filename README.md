# NRL Scraper

A Selenium-based web scraper that extracts detailed per-player and team-level match statistics from [nrl.com](https://www.nrl.com), organised by season and round and combined into master CSVs for analysis and modelling.

## Project Structure

```
nrl-scraper/
├── run.py                      ← entry point — only file you run
├── config.py                   ← match details and settings — only file you edit
├── scrapers/
│   ├── json_scraper.py         ← player + team stats from nrl.com's match JSON (default)
│   ├── driver.py               ← Chrome/Selenium setup
│   ├── match_scraper.py        ← per-player stats scraping (Selenium)
│   ├── team_scraper.py         ← team-level stats scraping (Selenium)
│   ├── draw_fetch.py           ← reads a season's fixtures from nrl.com
│   └── draw_2025.py, draw_2026.py  ← older hand-typed fixture lists
├── processing/
│   ├── combine.py              ← combines round CSVs into master files
│   ├── clean_*.py              ← type cleaning used by build_database.py
│   └── build_database.py       ← loads processed CSVs into nrl.db
├── tests/
│   ├── test_parsing.py         ← offline tests: python -m unittest discover tests
│   └── test_json_scraper.py
└── data/
    ├── raw/
    │   └── 2026/
    │       └── round_20/
    │           ├── player_stats/
    │           │   ├── panthers.csv
    │           │   └── broncos.csv
    │           └── team_stats/
    │               └── panthers_v_broncos.csv
    └── processed/
        ├── player_stats_2026.csv
        └── team_stats_2026.csv
```

## Setup

**1. Clone the repo**
```bash
git clone https://github.com/bowminett/nrl-scraper.git
cd nrl-scraper
```

**2. Install dependencies**
```bash
pip install selenium webdriver-manager pandas requests
```

Chrome must be installed. ChromeDriver is handled automatically — no manual setup needed.

## Usage

### Single Match

Edit the match details in `config.py`:
```python
HOME_TEAM = "Panthers"
AWAY_TEAM = "Broncos"
ROUND_NUM = "20"
YEAR = "2026"
```

For a single match with an unusual URL, paste the complete match URL into
`MATCH_URL` in `config.py`. Both player and team scrapers will use it when
running a single-match mode. Leave it as `None` to build the URL from the
configured teams, round, and year.

Choose a mode at the bottom of `run.py` and run:
```bash
python run.py
```

### Available Scrape Modes

Swap the function call at the bottom of `run.py` to change what gets scraped:

| Function | What it does |
|---|---|
| `scrape_player_single()` | Player stats for one match (from config.py) |
| `scrape_player_multiple(ROUND_20)` | Player stats for a full round |
| `scrape_team_single()` | Team stats for one match (from config.py) |
| `scrape_team_multiple(ROUND_20)` | Team stats for a full round |
| `scrape_all_single()` | Both player and team stats for one match |
| `scrape_all_multiple(ROUND_20)` | Both player and team stats for a full round |
| `scrape_all_multiple(ALL_FIXTURES)` | Full season, both stat types |

Hand-typed fixtures for 2025 and 2026 live in `scrapers/draw_2025.py` and
`scrapers/draw_2026.py` (`ROUND_1` … `GRAND_FINAL`, plus `ALL_FIXTURES`).

### Whole Seasons (fixtures read from nrl.com)

You don't need to type fixtures by hand. The nrl.com draw page loads its data
from a JSON endpoint (`https://www.nrl.com/draw/data?competition=111&season=2025&round=1`),
and `scrapers/draw_fetch.py` reads it:

```python
from scrapers.draw_fetch import fetch_season_draw

fixtures = fetch_season_draw(2019)
# [("Broncos", "Wests Tigers", "5", "2019", None, "https://www.nrl.com/draw/nrl-premiership/2019/round-5/broncos-v-wests-tigers/"), ...]
scrape_all_multiple(fixtures)
```

Each tuple is `(home, away, round, year, round_slug, match_url)`, the same
shape as the hand-typed lists plus the exact match-centre URL, so old team
slugs never have to be guessed. Only matches that have been played are
returned. To print a season's draw: `python scrapers/draw_fetch.py 2019`.

To scrape whole seasons, set the years at the bottom of `run.py` and run it:

```python
scrape_seasons([2025, 2026])          # JSON scraper (default, no browser)
scrape_seasons(range(2017, 2027))     # all ten seasons
scrape_seasons([2025], use_browser=True)  # the Selenium scrapers instead
```

#### The JSON scraper (default)

Every match-centre page loads its data from the same URL with `data` on the
end. Open one in a browser to see it:
<https://www.nrl.com/draw/nrl-premiership/2017/grand-final/storm-v-cowboys/data>

It holds both team lists (with each player's `playerId`), about 60 stats per
player, the team stats, the scoring summary and the round name.
`scrapers/json_scraper.py` reads it with `requests` and writes the **same CSVs**
as the Selenium scrapers (same folders, columns and text formats), so
`combine.py` and `build_database.py` don't change. The one gap: `Player URL`
is blank, because only the HTML table has the profile link. Use `Player ID`.

Checked against the Selenium output for 10 matches (2017 grand final, 2020
round 1, 2025 round 1): all 320 player rows and 896 team-stat values matched
after cleaning.

**How long does it take?** About 0.7 s per match including a 0.5 s pause
(`JSON_DELAY` in `config.py`). The 2020 season (169 matches) took under 2
minutes, so a full season is about 2½ minutes and ten seasons about
**25 minutes**. Failed matches are skipped and listed at the end of the run.

The Selenium scrapers still work (about 8 s per match, so ten seasons take
about 4½ hours). They're a fallback if nrl.com ever changes or removes the JSON.

> Checked against the hand-typed `draw_2025.py`: 211 of 213 fixtures matched.
> The two that differed (Dolphins v Rabbitohs, rounds 1 and 17) had home and
> away swapped in the hand-typed file, so their URLs returned 404 and those
> games are missing from the 2025 data scraped with it.

### Combining into Master CSVs

After scraping, run `combine.py` to merge all round CSVs into master files:

```bash
python processing/combine.py 2017 2018 2019
```

With no years it uses `COMBINE_YEARS` at the top of `combine.py`.

For each year this produces two files in `data/processed/`:
- `player_stats_{year}.csv` — one row per player per match
- `team_stats_{year}.csv` — one row per team per match

Both files can be joined on `Year`, `Round`, `Team`, and `Opponent` for combined analysis.

### Building the Database

After producing the processed CSVs for each season, run:

```bash
python processing/build_database.py
```

By default (`BUILD_YEARS` in `processing/build_database.py`) this loads the
processed CSVs for 2017–2026 into the `player_stats` and `team_stats` tables in
`nrl.db`. Seasons with no processed CSV are skipped with a warning.

## Output

### Player Stats
Saved to `data/raw/{year}/round_{round}/player_stats/` — one CSV per team per match.

Each CSV contains one row per player with 67 columns:

| Column | Description |
|---|---|
| Year, Round, Team, Opponent, Player | Match and player metadata |
| Stage | `regular`, `finals-week-1`, `finals-week-2`, `finals-week-3` or `grand-final` (also in team stats) |
| Player ID | nrl.com's numeric player id (see below) — **use this to identify a player** |
| Player URL | The player's profile link from the stats table (often a club website); blank for retired players |
| Match ID | nrl.com's numeric match id |
| Number, Position, Mins Played | Player details |
| Tries, Try Assists, Line Breaks, Line Break Assists | Attack |
| All Runs, All Run Metres, Post Contact Metres, Hit Ups | Running |
| Tackles Made, Missed Tackles, Tackle Efficiency | Defence |
| Kicks, Kicking Metres, Bomb Kicks, Grubbers, 40/20 | Kicking |
| Errors, Penalties, Sin Bins, Send Offs | Discipline |

Stat values are matched to their column by the table's header text, so a
blank cell, or an older season that lacks a column, leaves that stat empty
rather than shifting every later value into the wrong column.

Note: `Total Points` is the column nrl.com shows under **Fantasy**, i.e.
fantasy points, not match points (`Points` is match points).

#### Finding finals: use `Stage`, not `Round`

Finals are numbered after however many regular rounds that season had, so
the grand final was round 30 in 2017, round 24 in 2020 (COVID) and round 31
in 2025. `Stage` comes from nrl.com's round name ("Grand Final"), which is the
same every year:

```sql
SELECT DISTINCT Player FROM player_stats WHERE Stage = 'grand-final' AND Year = 2017;
```

#### Identifying players: use `Player ID`

Names are not unique (two David Fifitas, two Sione Katoas) and change
(Kalani Going became Kalani Leuluai-Going mid-2026). The match page embeds
its data as JSON (`#vue-match-centre`'s `q-data` attribute, also served at
`{match_url}data`), including each player's numeric `playerId`. The scraper
matches it to table rows by jersey number. Checked on real matches:

| Player | Seen as | Player ID | Profile URL |
|---|---|---|---|
| Kalani Going | Panthers, 2026 R1 | 504144 | penrithpanthers.com.au/…/kalani-going/ |
| Kalani Leuluai-Going | Panthers, 2026 R18 | 504144 | same |
| David Fifita | Titans, 2025 R2 | 506482 | titans.com.au/…/david-fifita/ |
| David Fifita | Rabbitohs, 2026 R18 | 506482 | nrl.com/players/…/south-sydney-rabbitohs/david-fifita/ |

The ID stays the same through a rename and a club change. The URL changes
with the club, and retired players have none, so it is not a safe key.

### Team Stats
Saved to `data/raw/{year}/round_{round}/team_stats/` — one CSV per match containing both teams.

Each CSV contains two rows (one per team) with columns including:

| Column | Description |
|---|---|
| Year, Round, Team, Opponent, Is_Home | Match metadata |
| Score, Result | Final score and win/loss/draw |
| Tries, Conversions, Penalty Goals | Scoring breakdown |
| Possession, Completion Rate | Ball control |
| Total Run Metres, Missed Tackles, Errors | Key performance stats |
| Interchanges Used, Sin Bins, Send Offs | Discipline |

## Configuration

All settings live in `config.py`:

| Setting | Default | Description |
|---|---|---|
| `HEADLESS` | `True` | `True` runs Chrome in the background |
| `WAIT_TIMEOUT` | `10` | Seconds to wait for page elements to load |
| `DELAY` | `1.5` | Seconds between requests (multiple scrapes) |
| `OUTPUT_DIR` | `data/raw` | Root output directory |

Set `HEADLESS = True` when running full season scrapes in the background. Keep `False` while debugging so you can see what the browser is doing.

## Notes

- For hand-typed fixtures, team names must match nrl.com URL slugs — use the team's short name as it appears in match URLs. `Wests Tigers` is handled automatically. Fixtures from `draw_fetch.py` carry their exact URL, so this doesn't matter.
- Rows scraped before `Player ID` existed (the original 2025–2026 data) have a blank ID. Re-scrape those seasons to fill it.
- Scrapes each game sequentially with a delay between requests — skips a match on error and continues rather than crashing the whole run.
- `combine.py` deduplicates automatically so it's safe to re-run after scraping additional rounds.
