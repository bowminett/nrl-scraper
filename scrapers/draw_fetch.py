# scrapers/draw_fetch.py
# Reads a season's fixtures from nrl.com instead of typing them by hand.
#
# The draw page (nrl.com/draw/) loads its fixtures from a JSON endpoint:
#   https://www.nrl.com/draw/data?competition=111&season=2025&round=1
# Each response holds one round's fixtures (with the exact match-centre URL)
# plus `filterRounds`, the list of every round in that season including finals.
#
# Usage:
#   from scrapers.draw_fetch import fetch_season_draw
#   fixtures = fetch_season_draw(2019)
#   # [("Eels", "Broncos", "1", "2019", None, "https://www.nrl.com/draw/..."), ...]

import time

import requests

DRAW_DATA_URL = "https://www.nrl.com/draw/data"
NRL_PREMIERSHIP = 111  # nrl.com competition id for the NRL (Telstra) Premiership
HEADERS = {"User-Agent": "Mozilla/5.0 (nrl-scraper)"}


def fetch_round(
    year: int, round_num: int, competition: int = NRL_PREMIERSHIP,
    session: requests.Session | None = None,
) -> dict:
    """Return the raw draw JSON for one round."""
    http = session or requests
    resp = http.get(
        DRAW_DATA_URL,
        params={"competition": competition, "season": year, "round": round_num},
        headers=HEADERS,
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def fixtures_from_round(data: dict, year: int, round_num: int, played_only: bool = True) -> list[tuple]:
    """
    Turn one round's draw JSON into fixture tuples:
        (home, away, round, year, round_slug, match_url)

    round_slug is None for normal rounds and e.g. "finals-week-1" for finals,
    matching the hand-typed draw_*.py files. match_url is the exact
    match-centre URL, so team slugs never have to be guessed.
    """
    fixtures = []
    for f in data.get("fixtures", []):
        if f.get("type") != "Match":
            continue
        if played_only and f.get("matchMode") != "Post":
            continue  # not played yet (or abandoned): no stats to scrape
        path = f["matchCentreUrl"]  # e.g. /draw/nrl-premiership/2025/finals-week-1/storm-v-bulldogs/
        slug = path.strip("/").split("/")[-2]
        fixtures.append((
            f["homeTeam"]["nickName"],
            f["awayTeam"]["nickName"],
            str(round_num),
            str(year),
            None if slug == f"round-{round_num}" else slug,
            "https://www.nrl.com" + path,
        ))
    return fixtures


def fetch_season_draw(
    year: int, competition: int = NRL_PREMIERSHIP,
    played_only: bool = True, delay: float = 0.5,
) -> list[tuple]:
    """
    Every fixture of one season, in round order (finals included).
    Makes one request per round (about 31), pausing `delay` seconds between.
    """
    with requests.Session() as session:
        first = fetch_round(year, 1, competition, session)
        rounds = sorted(r["value"] for r in first.get("filterRounds", []))
        fixtures = []
        for round_num in rounds:
            data = first if round_num == 1 else fetch_round(year, round_num, competition, session)
            fixtures.extend(fixtures_from_round(data, year, round_num, played_only))
            time.sleep(delay)
    return fixtures


if __name__ == "__main__":
    import sys

    season = int(sys.argv[1]) if len(sys.argv) > 1 else 2025
    for fixture in fetch_season_draw(season):
        print(fixture)
