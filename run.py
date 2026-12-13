# run.py
# ── Entry point — edit config.py to change teams/round/year ──────────────────
#
# Options:
#   scrape_player_single()    — one match, player stats
#   scrape_player_multiple()  — multiple matches, player stats
#   scrape_team_single()      — one match, team stats
#   scrape_team_multiple()    — multiple matches, team stats
#   scrape_all_single()       — one match, both player and team stats
#   scrape_all_multiple()     — multiple matches, both player and team stats
#   scrape_seasons([2025])    — whole seasons from nrl.com's JSON (no browser, fastest)
#
# Change the function call at the bottom to switch modes.

from scrapers.driver import get_driver
from scrapers.match_scraper import MatchScraper
from scrapers.team_scraper import TeamScraper
from config import HOME_TEAM, AWAY_TEAM, ROUND_NUM, ROUND_SLUG, YEAR, HEADLESS, MATCH_URL
import time
from scrapers.draw_2026 import *
import scrapers.draw_2025 as draw_2025
from scrapers.draw_fetch import fetch_season_draw
from scrapers.json_scraper import JsonScraper
from config import JSON_DELAY


def _unpack(fixture) -> tuple:
    """
    Accept both fixture shapes:
      hand-typed  (home, away, round, year[, round_slug])
      fetched     (home, away, round, year, round_slug, match_url)
    and always return all six fields.
    """
    home, away, round_num, year, *extra = fixture
    round_slug = extra[0] if len(extra) > 0 else None
    match_url = extra[1] if len(extra) > 1 else None
    return home, away, round_num, year, round_slug, match_url



# ── Player stats only ─────────────────────────────────────────────────────────

def scrape_player_single():
    """Scrape player stats for one match (uses config.py values)."""
    print(f"\nPlayer stats: {HOME_TEAM} vs {AWAY_TEAM} | Round {ROUND_NUM} {YEAR}")
    driver = get_driver(headless=HEADLESS)
    try:
        scraper = MatchScraper(driver)
        scraper.scrape(
            HOME_TEAM, AWAY_TEAM, ROUND_NUM, YEAR,
            round_slug=ROUND_SLUG, match_url=MATCH_URL,
        )
    finally:
        driver.quit()


def scrape_player_multiple(fixtures: list):
    """Scrape player stats for multiple matches."""
    print(f"\nScraping player stats for {len(fixtures)} matches...")
    driver = get_driver(headless=HEADLESS)
    scraper = MatchScraper(driver)
    try:
        for i, fixture in enumerate(fixtures):
            home, away, round_num, year, round_slug, match_url = _unpack(fixture)
            print(f"\n[{i+1}/{len(fixtures)}] {home} vs {away} | Round {round_num} {year}")
            try:
                scraper.scrape(
                    home, away, round_num, year,
                    round_slug=round_slug, match_url=match_url,
                )
            except Exception as e:
                print(f"  [ERROR] Skipping — {e}")
            time.sleep(1.5)
    finally:
        driver.quit()
    print("\nDone.")


# ── Team stats only ───────────────────────────────────────────────────────────

def scrape_team_single():
    """Scrape team stats for one match (uses config.py values)."""
    print(f"\nTeam stats: {HOME_TEAM} vs {AWAY_TEAM} | Round {ROUND_NUM} {YEAR}")
    driver = get_driver(headless=HEADLESS)
    try:
        scraper = TeamScraper(driver)
        scraper.scrape(
            HOME_TEAM, AWAY_TEAM, ROUND_NUM, YEAR,
            round_slug=ROUND_SLUG, match_url=MATCH_URL,
        )
    finally:
        driver.quit()


def scrape_team_multiple(fixtures: list):
    """Scrape team stats for multiple matches."""
    print(f"\nScraping team stats for {len(fixtures)} matches...")
    driver = get_driver(headless=HEADLESS)
    scraper = TeamScraper(driver)
    try:
        for i, fixture in enumerate(fixtures):
            home, away, round_num, year, round_slug, match_url = _unpack(fixture)
            print(f"\n[{i+1}/{len(fixtures)}] {home} vs {away} | Round {round_num} {year}")
            try:
                scraper.scrape(
                    home, away, round_num, year,
                    round_slug=round_slug, match_url=match_url,
                )
            except Exception as e:
                print(f"  [ERROR] Skipping — {e}")
            time.sleep(1.5)
    finally:
        driver.quit()
    print("\nDone.")


# ── Both player and team stats ────────────────────────────────────────────────

def scrape_all_single():
    """Scrape both player and team stats for one match (uses config.py values)."""
    print(f"\nFull scrape: {HOME_TEAM} vs {AWAY_TEAM} | Round {ROUND_NUM} {YEAR}")
    driver = get_driver(headless=HEADLESS)
    try:
        MatchScraper(driver).scrape(
            HOME_TEAM, AWAY_TEAM, ROUND_NUM, YEAR,
            round_slug=ROUND_SLUG, match_url=MATCH_URL,
        )
        TeamScraper(driver).scrape(
            HOME_TEAM, AWAY_TEAM, ROUND_NUM, YEAR,
            round_slug=ROUND_SLUG, match_url=MATCH_URL,
        )
    finally:
        driver.quit()


def scrape_all_multiple(fixtures: list):
    """Scrape both player and team stats for multiple matches."""
    print(f"\nFull scrape for {len(fixtures)} matches...")
    driver = get_driver(headless=HEADLESS)
    match_scraper = MatchScraper(driver)
    team_scraper = TeamScraper(driver)
    try:
        for i, fixture in enumerate(fixtures):
            home, away, round_num, year, round_slug, match_url = _unpack(fixture)
            print(f"\n[{i+1}/{len(fixtures)}] {home} vs {away} | Round {round_num} {year}")
            try:
                match_scraper.scrape(
                    home, away, round_num, year,
                    round_slug=round_slug, match_url=match_url,
                )
                team_scraper.scrape(
                    home, away, round_num, year,
                    round_slug=round_slug, match_url=match_url,
                )
            except Exception as e:
                print(f"  [ERROR] Skipping — {e}")
            time.sleep(1.5)
    finally:
        driver.quit()
    print("\nDone.")


# ── Whole seasons, fixtures read from nrl.com ──────────────────────────────

def scrape_json_multiple(fixtures: list) -> list[tuple]:
    """
    Scrape player + team stats for many matches from nrl.com's match JSON.
    No browser: about 1 second per match. Fixtures need their match URL
    (fetch_season_draw provides it). Returns the fixtures that failed.
    """
    scraper = JsonScraper()
    failed = []
    for i, fixture in enumerate(fixtures):
        home, away, round_num, year, round_slug, match_url = _unpack(fixture)
        print(f"[{i+1}/{len(fixtures)}] {home} vs {away} | Round {round_num} {year}")
        try:
            scraper.scrape(match_url, year, round_num, round_slug)
        except Exception as e:
            print(f"  [ERROR] Skipping: {e}")
            failed.append(fixture)
        time.sleep(JSON_DELAY)
    return failed


def scrape_seasons(years: list[int], use_browser: bool = False):
    """
    Fetch each season's draw from nrl.com, then scrape player + team stats.
    Uses the JSON scraper unless use_browser=True (the Selenium scrapers).
    """
    failed = []
    for year in years:
        fixtures = fetch_season_draw(year)
        print(f"\n=== {year}: {len(fixtures)} played matches ===")
        if use_browser:
            scrape_all_multiple(fixtures)
        else:
            failed += scrape_json_multiple(fixtures)
    if failed:
        print(f"\n{len(failed)} matches failed; rerun them with scrape_json_multiple(...):")
        for f in failed:
            print("  ", f)
    print("\nDone.")


# ── Run ───────────────────────────────────────────────────────────────────────
# Swap the function call below to change mode:
#
#   scrape_player_single()            one match, player stats (from config.py)
#   scrape_player_multiple(ROUND_21)  one round, player stats
#   scrape_player_multiple(ALL_FIXTURES) full season, player stats
#
#   scrape_team_single()              one match, team stats (from config.py)
#   scrape_team_multiple(ROUND_21)    one round, team stats
#   scrape_team_multiple(ALL_FIXTURES)   full season, team stats
#
#   scrape_all_single()               one match, both
#   scrape_all_multiple(ROUND_21)     one round, both
#
#   scrape_all_multiple(fetch_season_draw(2019))  one season, fixtures from nrl.com
#   scrape_seasons(range(2017, 2027))             ten seasons from JSON (~40 min)
#   scrape_seasons([2025], use_browser=True)      same, with the Selenium scrapers

if __name__ == "__main__":
    # About 4 minutes a season. Change the years and rerun, or do all ten at once.
    scrape_seasons([2025, 2026])
