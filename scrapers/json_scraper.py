# scrapers/json_scraper.py
# Scrapes player and team stats from nrl.com's match JSON. No browser needed.
#
# Every match-centre page loads its data from the same URL with "data" on the
# end, e.g.
#   https://www.nrl.com/draw/nrl-premiership/2017/grand-final/storm-v-cowboys/data
# That JSON has both team lists (with each player's numeric playerId), ~60
# stats per player, the team stats, the scoring summary and the round name.
#
# Output is written in the same folders, with the same columns and the same
# text formats ("80:00", "66.67%", "5/6") as the Selenium scrapers, so
# combine.py and build_database.py work unchanged.
#
# Usage:
#   scraper = JsonScraper()
#   df_home, df_away, df_team = scraper.scrape(match_url, "2017", "30")

from pathlib import Path

import pandas as pd
import requests

from config import OUTPUT_DIR, STAT_HEADERS
from scrapers.match_scraper import ID_COLUMNS
from scrapers.url_helpers import match_stage

HEADERS = {"User-Agent": "Mozilla/5.0 (nrl-scraper)"}

# Team stat titles in the JSON that the Selenium scraper saved under another name.
TEAM_RENAMES = {"USED": "INTERCHANGES USED"}


class JsonScraper:
    def __init__(self, session: requests.Session | None = None):
        self.http = session or requests.Session()

    def fetch(self, match_url: str) -> dict:
        resp = self.http.get(match_url.rstrip("/") + "/data", headers=HEADERS, timeout=30)
        resp.raise_for_status()
        return resp.json()

    def scrape(
        self, match_url: str, year: str, round_num: str, round_slug: str | None = None,
    ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """Scrape one match. Returns (home players, away players, team stats) and saves CSVs."""
        print(f"  Fetching: {match_url}")
        match = self.fetch(match_url)
        df_home, df_away = player_frames(match, year, round_num, round_slug)
        df_team = team_frame(match, year, round_num, round_slug)

        home, away = team_name(match["homeTeam"]), team_name(match["awayTeam"])
        print(f"    {home}: {len(df_home)} players, {away}: {len(df_away)} players")
        out = Path(OUTPUT_DIR) / str(year) / f"round_{round_num}"
        save(df_home, out / "player_stats" / f"{slug(home)}.csv")
        save(df_away, out / "player_stats" / f"{slug(away)}.csv")
        save(df_team, out / "team_stats" / f"{slug(home)}_v_{slug(away)}.csv")
        return df_home, df_away, df_team


# ── Pure helpers (no network, so they are easy to test) ──────────────────────

def team_name(team: dict) -> str:
    return team["nickName"]


def slug(name: str) -> str:
    return name.lower().replace(" ", "_")


def save(df: pd.DataFrame, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)


def mmss(seconds) -> str | None:
    """4800 -> "80:00", the format the match page shows."""
    if seconds is None:
        return None
    seconds = int(round(seconds))
    return f"{seconds // 60}:{seconds % 60:02d}"


def player_frames(
    match: dict, year: str, round_num: str, round_slug: str | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """One row per player who has stats, columns ID_COLUMNS + STAT_HEADERS."""
    stage = match_stage(round_slug, match.get("roundTitle"))
    stats = match.get("stats", {}).get("players", {})
    # meta maps each JSON field to the column title shown on the page,
    # e.g. {"name": "allRunMetres", "title": "All Run Metres"}.
    fields = {
        s["title"]: s for group in stats.get("meta", []) for s in group.get("stats", [])
    }
    frames = []
    for side, other in (("homeTeam", "awayTeam"), ("awayTeam", "homeTeam")):
        roster = {p["playerId"]: p for p in match[side].get("players", [])}
        rows = []
        for ps in stats.get(side, []):
            p = roster.get(ps.get("playerId"), {})
            row = {
                "Year": year,
                "Round": round_num,
                "Stage": stage,
                "Team": team_name(match[side]),
                "Opponent": team_name(match[other]),
                "Player": f"{p.get('firstName', '')} {p.get('lastName', '')}".strip(),
                "Player ID": ps.get("playerId"),
                "Player URL": None,  # only the HTML table has the profile link
                "Match ID": match.get("matchId"),
                "Number": p.get("number"),
                "Position": p.get("position"),
            }
            for header in STAT_HEADERS:
                if header in row:
                    continue
                field = fields.get(header)
                row[header] = format_stat(ps, field) if field else None
            rows.append(row)
        frames.append(pd.DataFrame(rows, columns=ID_COLUMNS + STAT_HEADERS))
    return frames[0], frames[1]


def format_stat(ps: dict, field: dict):
    """Write a stat the way the page's table shows it."""
    value = ps.get(field["name"])
    if value is None:
        return "-"  # what the page shows for a stat with no value
    units = field.get("units")
    if field["name"] == "minutesPlayed":
        return f"{int(value)}:00"  # whole minutes, as the page shows them
    if units == "Seconds" and field["name"].startswith("stint"):
        return mmss(value)
    if units == "Seconds":
        return f"{value}s"
    if field.get("type") == "Percentage":
        return f"{value}%"
    return value


def team_frame(match: dict, year: str, round_num: str, round_slug: str | None = None) -> pd.DataFrame:
    """Two rows (home, away) with the same columns as TeamScraper."""
    stage = match_stage(round_slug, match.get("roundTitle"))
    home, away = match["homeTeam"], match["awayTeam"]
    rows = []
    for team, other, is_home, side in ((home, away, True, "homeValue"), (away, home, False, "awayValue")):
        scoring = team.get("scoring", {})
        events = [e for e in match.get("timeline", []) if e.get("teamId") == team.get("teamId")]
        row = {
            "Year": year, "Round": round_num, "Stage": stage,
            "Team": team_name(team), "Opponent": team_name(other), "Is_Home": is_home,
            "TRIES": scoring.get("tries", {}).get("made", 0),
            "SIN BINS": sum(e.get("type") == "SinBin" for e in events),
            "SEND OFFS": sum(e.get("type") == "SendOff" for e in events),
            "HALF TIME": scoring.get("halfTimeScore", 0),
            "CONVERSIONS": shots(scoring.get("conversions")),
            "1 POINT FIELD GOALS": shots(scoring.get("onePointFieldGoals")),
            "2 POINT FIELD GOALS": shots(scoring.get("twoPointFieldGoals")),
            "PENALTY GOALS": shots(scoring.get("penaltyGoals")),
        }
        for group in match.get("stats", {}).get("groups", []):
            for stat in group.get("stats", []):
                title = stat["title"].upper()
                row[TEAM_RENAMES.get(title, title)] = format_team_stat(stat, stat.get(side, {}))
        row["SCORE"] = team.get("score", 0)
        rows.append(row)

    h, a = rows[0]["SCORE"], rows[1]["SCORE"]
    rows[0]["RESULT"], rows[1]["RESULT"] = (
        ("WIN", "LOSS") if h > a else ("LOSS", "WIN") if h < a else ("DRAW", "DRAW")
    )
    return pd.DataFrame(rows)


def shots(made_attempts: dict | None):
    """{"made": 5, "attempts": 6} -> "5/6"; 0 when there were none, like the page."""
    if not made_attempts or not made_attempts.get("attempts"):
        return 0
    return f"{made_attempts.get('made', 0)}/{made_attempts['attempts']}"


def format_team_stat(stat: dict, side_value: dict):
    value = side_value.get("value")
    if value is None:
        return None
    kind, units = stat.get("type"), stat.get("units")
    if units == "Minutes":  # Time In Possession is really seconds
        return mmss(value)
    if units == "Seconds":
        return f"{value:g}s"
    if kind in ("Percentage", "PercentageCombined", "PercentageAndFraction"):
        return f"{value:g}%"
    return int(value) if float(value).is_integer() else value
