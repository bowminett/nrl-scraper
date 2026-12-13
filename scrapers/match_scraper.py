# scrapers/match_scraper.py
# Scrapes player stats for a single NRL match

import json

import pandas as pd
from pathlib import Path
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from config import STAT_HEADERS, OUTPUT_DIR, WAIT_TIMEOUT
from scrapers.url_helpers import build_match_url, match_stage

# Columns written before the stats, in this order.
ID_COLUMNS = ["Year", "Round", "Stage", "Team", "Opponent", "Player", "Player ID", "Player URL", "Match ID"]

# Reads one player-stats table in a single browser round trip.
# Returns the bottom header row (expanded by colspan, so header i lines up
# with cell i in every body row) and, for each body row, its cell texts and
# the player link's href.
_READ_TABLE_JS = """
const table = arguments[0];
const headRows = table.querySelectorAll('thead tr');
const headers = [];
for (const th of headRows[headRows.length - 1].children) {
    const text = th.innerText.trim().replace(/\\s+/g, ' ');
    for (let i = 0; i < (th.colSpan || 1); i++) headers.push(text);
}
const rows = [];
for (const tr of table.querySelectorAll('tbody tr.table-tbody__tr')) {
    const link = tr.querySelector('td.table-tbody__td--player-name a');
    rows.push({
        cells: [...tr.children].map(td => td.innerText.trim()),
        href: link ? link.getAttribute('href') : null,
    });
}
return {headers: headers, rows: rows};
"""


class MatchScraper:
    """
    Scrapes per-player stats for both teams in a single NRL match.

    Usage:
        scraper = MatchScraper(driver)
        df_home, df_away = scraper.scrape("Panthers", "Broncos", "20", "2026")
    """

    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, WAIT_TIMEOUT)
        self._warned_headers: set[str] = set()

    def scrape(
        self,
        home_team: str,
        away_team: str,
        round_num: str,
        year: str,
        round_slug: str | None = None,
        match_url: str | None = None,
    ) -> tuple[pd.DataFrame, pd.DataFrame]:
        """
        Scrape one match. Returns (df_home, df_away).
        Also saves both CSVs to OUTPUT_DIR.
        """
        url = match_url or self._build_url(
            home_team, away_team, round_num, year, round_slug
        )
        print(f"  Navigating to: {url}")
        self.driver.get(url)

        match = self._read_match_data()
        match_id = match.get("matchId")
        stage = match_stage(round_slug, match.get("roundTitle"))

        self._click_player_stats_tab()

        df_home = self._scrape_team(
            home_team, away_team, round_num, year,
            match_id, match.get("homeTeam", {}).get("players", []), stage,
        )
        self._switch_to_away_team(away_team)
        df_away = self._scrape_team(
            away_team, home_team, round_num, year,
            match_id, match.get("awayTeam", {}).get("players", []), stage,
        )

        self._save(df_home, home_team, round_num, year)
        self._save(df_away, away_team, round_num, year)

        return df_home, df_away

    # ── Private methods ───────────────────────────────────────────────────────

    def _build_url(self, home_team, away_team, round_num, year, round_slug=None) -> str:
        return build_match_url(home_team, away_team, round_num, year, round_slug)

    def _read_match_data(self) -> dict:
        """
        The match centre page embeds its data as JSON in the q-data attribute
        of #vue-match-centre. It includes each player's numeric playerId, which
        stays the same when a player changes club or surname.
        Returns {} if it can't be found, so the scrape still works without IDs.
        """
        try:
            el = self.wait.until(
                EC.presence_of_element_located((By.ID, "vue-match-centre"))
            )
            return json.loads(el.get_attribute("q-data")).get("match", {})
        except Exception as e:
            print(f"    [WARN] No embedded match data, Player ID will be blank ({e})")
            return {}

    def _click_player_stats_tab(self):
        """Click the Player Stats tab on the match centre page."""
        btn = self.wait.until(
            EC.element_to_be_clickable((By.XPATH, "//a[contains(.,'Player Stats')]"))
        )
        btn.click()

    def _switch_to_away_team(self, away_team: str):
        """Click the away team button to switch the stats table."""
        btn = self.wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, f"//button[contains(.,'{away_team}')]")
            )
        )
        btn.click()
        # Wait for away table to render
        self.wait.until(
            EC.presence_of_element_located((
                By.XPATH,
                f"//caption[contains(., '{away_team} Player Stats')]",
            ))
        )

    def _scrape_team(
        self,
        team: str,
        opponent: str,
        round_num: str,
        year: str,
        match_id: str | None = None,
        roster: list[dict] | None = None,
        stage: str = "regular",
    ) -> pd.DataFrame:
        """Extract all player rows for one team."""
        table = self.driver.find_element(
            By.XPATH,
            f"//caption[contains(., '{team} Player Stats')]/parent::table",
        )
        data = self.driver.execute_script(_READ_TABLE_JS, table)
        headers = data["headers"]
        self._warn_unknown_headers(headers)

        meta = {"Year": year, "Round": round_num, "Stage": stage, "Team": team,
                "Opponent": opponent, "Match ID": match_id}
        players = []
        for row in data["rows"]:
            player = parse_row(headers, row["cells"], row["href"], meta, roster or [])
            if player:
                players.append(player)

        print(f"    {team}: {len(players)} players scraped")
        return pd.DataFrame(players, columns=ID_COLUMNS + STAT_HEADERS)

    def _warn_unknown_headers(self, headers: list[str]):
        """Say once per header if nrl.com shows a column we don't store."""
        known = set(STAT_HEADERS) | {"", "Player"}
        for h in headers:
            if h not in known and h not in self._warned_headers:
                self._warned_headers.add(h)
                print(f"    [WARN] Unknown stat column on page, not saved: {h!r}")

    def _save(self, df: pd.DataFrame, team: str, round_num: str, year: str):
        """Save a team's stats to CSV."""
        out_dir = Path(OUTPUT_DIR) / year / f"round_{round_num}" / "player_stats"
        out_dir.mkdir(parents=True, exist_ok=True)

        slug = team.lower().replace(" ", "_")
        path = out_dir / f"{slug}.csv"
        df.to_csv(path, index=False)
        print(f"    Saved -> {path}")


# ── Pure parsing helpers (no browser needed, so they are easy to test) ───────

def parse_row(
    headers: list[str],
    cells: list[str],
    href: str | None,
    meta: dict,
    roster: list[dict],
) -> dict | None:
    """
    Turn one table row into a dict, matching each cell to the header above it.

    Matching by header name (instead of by position after dropping blank
    cells) means a blank cell, or a season with fewer stat columns, can't
    shift values into the wrong column: a stat the page doesn't show is
    left empty rather than filled with its neighbour's value.
    Returns None for rows without a player name.
    """
    by_header = {}
    for header, value in zip(headers, cells):
        if header and header not in by_header:
            by_header[header] = value

    name = " ".join(by_header.get("Player", "").split())  # cell can contain line breaks
    if not name:
        return None

    player = {
        "Year": meta.get("Year"),
        "Round": meta.get("Round"),
        "Stage": meta.get("Stage", "regular"),
        "Team": meta.get("Team"),
        "Opponent": meta.get("Opponent"),
        "Player": name,
        "Player ID": find_player_id(roster, by_header.get("Number"), name),
        "Player URL": href,
        "Match ID": meta.get("Match ID"),
    }
    for header in STAT_HEADERS:
        player[header] = by_header.get(header)
    return player


def find_player_id(roster: list[dict], number: str | None, name: str) -> int | None:
    """
    Look up a player's numeric nrl.com playerId in the match's team list.
    Jersey number is unique within a team in one match, so try that first;
    fall back to the full name.
    """
    if number:
        for p in roster:
            if str(p.get("number")) == str(number).strip():
                return p.get("playerId")
    for p in roster:
        if f"{p.get('firstName', '')} {p.get('lastName', '')}".strip() == name:
            return p.get("playerId")
    return None
